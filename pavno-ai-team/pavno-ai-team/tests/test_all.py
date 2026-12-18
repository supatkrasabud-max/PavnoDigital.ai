import base64
import csv
import hashlib
import hmac
import json
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from types import SimpleNamespace

import pytest
from starlette.testclient import TestClient

from app.agents import Team
from app.ledger import (SET_DEBT, SET_SAVING_GOAL, CsvBackend, Ledger, format_report, num,
                        period_range, summarize, today)
from app.line_api import split_text
from app.main import STRIPE_PLACEHOLDER, build_app, verify_stripe


def cfg(**kw):
    base = dict(LINE_CHANNEL_SECRET="linesecret", LINE_CHANNEL_ACCESS_TOKEN="x", LINE_GROUP_ID="G1",
                CEO_USER_ID="U_CEO", ALLOWED_USER_IDS=[], ANTHROPIC_API_KEY="k",
                MODEL_LEAD="lead", MODEL_WORKER="worker", STRIPE_WEBHOOK_SECRET="whsec",
                NOTIFY_EACH_SALE=True, CRON_SECRET="cron", APPROVAL_THRESHOLD=2000.0,
                TIMEZONE="Asia/Bangkok")
    base.update(kw)
    return SimpleNamespace(**base)


class FakeClaude:
    """จำลอง Claude: เล่นตามสคริปต์คำตอบที่เตรียมไว้"""

    def __init__(self, script):
        self.script = list(script)
        self.calls = []

    def create(self, **body):
        self.calls.append(body)
        step = self.script.pop(0)
        if isinstance(step, str):
            return {"stop_reason": "end_turn", "content": [{"type": "text", "text": step}]}
        name, args = step
        return {"stop_reason": "tool_use",
                "content": [{"type": "tool_use", "id": f"t{len(self.calls)}", "name": name, "input": args}]}


class FakeLine:
    def __init__(self):
        self.sent = []

    def reply_or_push(self, token, to, text):
        self.sent.append(("reply", to, text))

    def push(self, to, text):
        self.sent.append(("push", to, text))


@pytest.fixture
def ledger(tmp_path):
    return Ledger(CsvBackend(str(tmp_path)))


# ------------------------------------------------------------------ ledger

def test_summary_math(ledger):
    ledger.set_setting(SET_DEBT, 3_000_000)
    ledger.add_entry("capital", "เงินทุน", 10_000)
    ledger.add_entry("income", "ขายไฟล์ PDF (เว็บ/Stripe)", 99, channel="เว็บ PAVNO")
    ledger.add_entry("income", "ค่าคอม Shopee Affiliate", 299, channel="Shopee")
    ledger.add_entry("expense", "ค่าโฆษณา", 4_500)
    ledger.add_entry("debt_payment", "เงินกู้", 1_000)
    ledger.add_entry("saving", "เงินเก็บบริษัท", 500)
    s = ledger.summary(*period_range("this_month"))
    assert s["income"] == 398 and s["expense"] == 4500
    assert s["net_profit"] == -4102
    assert s["saving"] == 500 and s["saving_total"] == 500
    assert s["cash_balance"] == 10_000 + 398 - 4500 - 1000 - 500
    assert s["debt_remaining"] == 2_999_000
    ads = next(b for b in s["budget_status"] if b["category"] == "ค่าโฆษณา")
    assert ads["over"] is True  # งบค่าโฆษณา 3,000
    assert s["income_by_channel"] == {"เว็บ PAVNO": 99, "Shopee": 299}
    text = format_report(s, "ทดสอบ")
    assert "เกินงบ" in text and "หนี้คงเหลือ: 2,999,000 บาท" in text


def test_sheet_columns_are_thai_and_match_web_app(tmp_path):
    """แถวที่บอทเขียนต้องอยู่ในแท็บ/คอลัมน์เดียวกับเว็บแอป Yuki Ledger"""
    led = Ledger(CsvBackend(str(tmp_path)))
    led.add_entry("income", "ค่าคอม Shopee Affiliate", 1250, channel="Shopee", note="รอบ 15")
    with open(tmp_path / "รายการ.csv", encoding="utf-8") as f:
        head, row = list(csv.reader(f))[:2]
    assert head[:9] == ["ID", "วันที่", "ประเภท", "ช่องทาง", "หมวด", "จำนวนเงิน", "ชำระด้วย", "หมายเหตุ", "บันทึกเมื่อ"]
    assert row[2] == "รายรับ" and row[3] == "Shopee" and float(row[5]) == 1250
    assert led.entries()[0]["kind"] == "income"


def test_goals_and_channels(ledger):
    month = today().strftime("%Y-%m")
    ledger.set_goal(None, 30000, 15000, 5000)
    assert ledger.goal_for(month) == {"income": 30000, "profit": 15000, "saving": 5000, "custom": False}
    ledger.set_goal(month, 50000, 20000, 8000)
    assert ledger.goal_for(month)["custom"] is True and ledger.goal_for(month)["income"] == 50000
    ledger.set_channel("Lazada", 3000)
    assert ledger.channels()["Lazada"] == 3000
    ledger.add_entry("income", "รายรับอื่น", 1000, channel="Lazada")
    ledger.set_setting(SET_SAVING_GOAL, 100000)
    s = ledger.summary(*period_range("this_month"))
    p = s["month_progress"]
    assert p["income"] == 1000 and p["income_goal"] == 50000 and p["saving_goal"] == 8000
    assert {"name": "Lazada", "target": 3000.0, "income": 1000.0} in s["channels"]
    text = format_report(s, "เป้า")
    assert "🎯 เป้าเดือน" in text and "Lazada" in text and "เงินเก็บสะสม" in text


def test_numbers_from_sheet_strings():
    assert num("1,200.50") == 1200.5 and num("") == 0 and num(None) == 0 and num(7) == 7


def test_summary_period_filter():
    rows = [{"date": "2026-10-31", "kind": "income", "category": "pdf", "amount": 100},
            {"date": "2026-11-02", "kind": "income", "category": "pdf", "amount": 200}]
    s = summarize(rows, {}, 0, date(2026, 11, 1), date(2026, 11, 30))
    assert s["income"] == 200 and s["cash_balance"] == 300


def test_validation_and_dedupe(ledger):
    with pytest.raises(ValueError):
        ledger.add_entry("income", "pdf", -5)
    with pytest.raises(ValueError):
        ledger.add_entry("gift", "pdf", 5)
    ledger.add_entry("income", "pdf", 99, ref="cs_1")
    with pytest.raises(ValueError):
        ledger.add_entry("income", "pdf", 99, ref="cs_1")


def test_period_ranges():
    s, e = period_range("last_week")
    assert e - s == timedelta(days=6) and s.weekday() == 0
    s, e = period_range("last_month")
    assert s.day == 1 and (e + timedelta(days=1)).day == 1


def test_split_text():
    parts = split_text("ก" * 12000)
    assert len(parts) == 3 and all(len(p["text"]) <= 4900 for p in parts)


# ------------------------------------------------------------------ agents

def test_ami_delegates_and_asks_yuki(ledger):
    claude = FakeClaude([
        ("delegate", {"agent": "marketing", "task": "แผนโพสต์ 1 สัปดาห์"}),   # Ami
        "แผน: โพสต์ 5 วัน งบโฆษณา 1,000 บาท",                                # ฝ่ายการตลาด
        ("ask_yuki", {"request": "ขออนุมัติงบโฆษณา 1,000 บาท"}),            # Ami
        ("request_approval", {"category": "ads", "amount": 1000, "reason": "บูสต์โพสต์"}),  # Yuki
        "สร้างคำขอแล้วค่ะ",                                                  # Yuki
        "สรุป: ฝ่ายการตลาดทำแผนแล้ว รออนุมัติงบ 1,000 บาท",                     # Ami
    ])
    team = Team(claude, ledger, cfg())
    out = team.handle("Ami ทำแผนการตลาดสัปดาห์นี้", "U_CEO", "G1", is_group=True)
    assert out.startswith("Ami: สรุป")
    assert [c["model"] for c in claude.calls] == ["lead", "worker", "lead", "lead", "lead", "lead"]
    pend = ledger.pending_approvals()
    assert len(pend) == 1 and float(pend[0]["amount"]) == 1000
    # CEO อนุมัติด้วยข้อความ (ไม่เรียก AI)
    msg = team.handle(f"อนุมัติ {pend[0]['id']}", "U_CEO", "G1", True)
    assert "อนุมัติแล้ว" in msg and not ledger.pending_approvals()


def test_non_ceo_cannot_add_capital_or_approve(ledger):
    claude = FakeClaude([("add_entry", {"kind": "capital", "category": "ceo", "amount": 5000}),
                         "ทำไม่ได้ค่ะ"])
    team = Team(claude, ledger, cfg(ALLOWED_USER_IDS=["U_CEO", "U_STAFF"]))
    team.handle("Yuki บันทึกเงินทุน 5000", "U_STAFF", "G1", True)
    tool_result = claude.calls[1]["messages"][-1]["content"][0]
    assert tool_result["is_error"] and "CEO" in tool_result["content"]
    assert ledger.entries() == []
    r = ledger.request_approval("ads", 500, "x", "Ami")
    assert "เฉพาะ CEO" in team.handle(f"อนุมัติ {r['id']}", "U_STAFF", "G1", True)


def test_group_ignores_unaddressed_messages(ledger):
    team = Team(FakeClaude([]), ledger, cfg())
    assert team.handle("กินข้าวยัง", "U_CEO", "G1", True) is None
    assert team.handle("groupid", "U_X", "G1", True) == "Group ID: G1"


# ------------------------------------------------------------------ http

def line_sig(body: bytes) -> str:
    return base64.b64encode(hmac.new(b"linesecret", body, hashlib.sha256).digest()).decode()


def stripe_sig(body: bytes) -> str:
    t = str(int(time.time()))
    v = hmac.new(b"whsec", f"{t}.".encode() + body, hashlib.sha256).hexdigest()
    return f"t={t},v1={v}"


def test_line_webhook(ledger):
    line = FakeLine()
    team = Team(FakeClaude([("add_entry", {"kind": "expense", "category": "ads", "amount": 800}),
                            "บันทึกค่าโฆษณา 800 บาทแล้วค่ะ"]), ledger, cfg())
    client = TestClient(build_app(team, line, cfg()))
    body = json.dumps({"events": [{"type": "message", "replyToken": "r",
                                   "source": {"type": "group", "groupId": "G1", "userId": "U_CEO"},
                                   "message": {"type": "text", "text": "ยูกิ จ่ายค่าโฆษณา 800"}}]}).encode()
    assert client.post("/callback", content=body, headers={"x-line-signature": "bad"}).status_code == 400
    assert client.post("/callback", content=body, headers={"x-line-signature": line_sig(body)}).status_code == 200
    assert line.sent[0][2].startswith("Yuki: บันทึก")
    assert ledger.entries()[0]["amount"] == 800


def test_stripe_webhook_records_once(ledger):
    line = FakeLine()
    client = TestClient(build_app(Team(FakeClaude([]), ledger, cfg()), line, cfg()))
    ev = {"type": "checkout.session.completed",
          "data": {"object": {"id": "cs_123", "payment_status": "paid", "amount_total": 29900,
                              "metadata": {"category": "bundle"}}}}
    body = json.dumps(ev).encode()
    r1 = client.post("/stripe/webhook", content=body, headers={"stripe-signature": stripe_sig(body)})
    r2 = client.post("/stripe/webhook", content=body, headers={"stripe-signature": stripe_sig(body)})
    bad = client.post("/stripe/webhook", content=body, headers={"stripe-signature": "t=1,v1=zz"})
    assert "recorded" in r1.json() and "skipped" in r2.json() and bad.status_code == 400
    assert [e["amount"] for e in ledger.entries()] == [299.0]
    assert "299 บาท" in line.sent[0][2]


def test_stripe_rejects_placeholder_secret():
    body, t = b"{}", str(int(time.time()))

    def header(secret):
        return f"t={t},v1=" + hmac.new(secret.encode(), f"{t}.".encode() + body, hashlib.sha256).hexdigest()

    assert verify_stripe("whsec_real", body, header("whsec_real"))
    assert not verify_stripe(STRIPE_PLACEHOLDER, body, header(STRIPE_PLACEHOLDER))
    assert not verify_stripe("", body, header(""))
    # ต้องตรงกับค่าที่สคริปต์ติดตั้งใส่ไว้
    script = Path(__file__).parent.parent / "deploy" / "cloudshell-setup.sh"
    assert f"printf '{STRIPE_PLACEHOLDER}' | put_secret STRIPE_WEBHOOK_SECRET" in script.read_text(encoding="utf-8")


def test_cron_report(ledger):
    line = FakeLine()
    ledger.add_entry("income", "pdf", 99, on_date=period_range("last_week")[0].isoformat())
    client = TestClient(build_app(Team(FakeClaude(["ยอดยังต่ำ ควรเพิ่มโพสต์"]), ledger, cfg()), line, cfg()))
    assert client.get("/cron/weekly?key=wrong").status_code == 403
    r = client.get("/cron/weekly?key=cron")
    assert r.status_code == 200 and "รายรับ: 99 บาท" in r.text and "ความเห็นและงานถัดไปจาก Yuki" in r.text
    assert line.sent[0][0] == "push" and line.sent[0][1] == "G1"


def test_cron_daily_pushes_to_ceo_when_no_group(ledger):
    line = FakeLine()
    ledger.add_entry("income", "ค่าคอม Shopee Affiliate", 450, channel="Shopee",
                     on_date=period_range("yesterday")[0].isoformat())
    c = cfg(LINE_GROUP_ID="")
    client = TestClient(build_app(Team(FakeClaude(["ทำคลิปเพิ่ม 2 คลิป"]), ledger, c), line, c))
    r = client.get("/cron/daily?key=cron")
    assert r.status_code == 200 and "รายรับ: 450 บาท" in r.text and "🎯 เป้าเดือน" in r.text
    assert line.sent[0] == ("push", "U_CEO", "Yuki: " + r.text)


def test_strangers_ignored_and_quick_commands(ledger):
    team = Team(FakeClaude([]), ledger, cfg())
    assert team.handle("Ami ขอดูบัญชี", "U_STRANGER", "U_STRANGER", False) is None
    assert "สรุปวันนี้" in team.handle("วิธีใช้", "U_CEO", "U_CEO", False)
    assert "🎯 เป้าเดือน" in team.handle("เป้า", "U_CEO", "U_CEO", False)


def test_thai_names_route(ledger):
    team = Team(FakeClaude(["สวัสดีค่ะ CEO"]), ledger, cfg())
    assert team.handle("อามิ สวัสดี", "U_CEO", "G1", True) == "Ami: สวัสดีค่ะ CEO"
    assert team.handle("amiga hello", "U_CEO", "G1", True) is None


def test_messages_use_ami_and_yuki_avatars():
    y = split_text("Yuki: บันทึกแล้วค่ะ")
    assert y[0]["text"] == "บันทึกแล้วค่ะ"
    assert y[0]["sender"]["name"] == "Yuki" and y[0]["sender"]["iconUrl"].endswith("/yuki-photo.png")
    assert y[0]["sender"]["iconUrl"].startswith("https://")
    assert split_text("Ami: ok")[0]["sender"]["name"] == "Ami"
    assert "sender" not in split_text("วิธีใช้ ...")[0]


def test_ceo_can_use_two_phones(ledger):
    team = Team(FakeClaude(["สวัสดีค่ะ"]), ledger, cfg(CEO_USER_ID="U_CEO, U_PHONE2"))
    assert team.is_ceo("U_PHONE2") and team.is_ceo("U_CEO") and not team.is_ceo("U_X")
    assert team.handle("เป้า", "U_PHONE2", "U_PHONE2", False) is not None
    assert team.handle("เป้า", "U_X", "U_X", False) is None


def test_group_name_mid_sentence(ledger):
    team = Team(FakeClaude(["สวัสดีค่ะ CEO"]), ledger, cfg())
    assert team.handle("สวัสดี Ami", "U_CEO", "G1", True) == "Ami: สวัสดีค่ะ CEO"
    assert team.handle("ไปกินข้าวกัน", "U_CEO", "G1", True) is None
    assert team.handle("amiga hello", "U_CEO", "G1", True) is None


# ------------------------------------------------------------------ พนักงาน Affiliate / Sales

from app.pipelines import (AFF_CHECK, AFF_FAIL, AFF_PASS, LEAD_INBOUND, LEAD_OK, LEAD_REPLY, LEAD_WAIT,
                           parse_commission, score_product, with_disclosure)


def as_json(items):
    return "ผลการค้น\n```json\n" + json.dumps(items, ensure_ascii=False) + "\n```"


AFF_ITEMS = [
    {"platform": "Shopee", "product": "ที่ตักน้ำแข็งพับได้", "url": "https://shopee.co.th/x", "price": 199,
     "commission": "12%", "rating": 4.8, "s_demand": 4, "s_clip": 5, "angle": "ก่อน/หลัง",
     "hook": "ตู้เย็นรกแค่ไหนก็จบ", "script": "ช็อต1...", "caption": "ของมันต้องมี", "post_time": "20:00",
     "source": "https://example.com/trend"},
    {"platform": "TikTok Shop", "product": "แปรงล้างขวด", "url": "", "price": 89, "commission": "",
     "rating": "", "s_demand": 5, "s_clip": 5, "s_commission": 3, "s_rating": 4, "caption": "#ค่าคอม",
     "source": "https://example.com/b"},
    {"platform": "Shopee", "product": "สายชาร์จถูก", "price": 39, "commission": "3%", "rating": 4.2,
     "s_demand": 3, "s_clip": 2, "source": "https://example.com/c"},
]


def test_affiliate_scoring_rules():
    assert parse_commission("12%", 200) == (24.0, 12.0)
    assert parse_commission("20 บาท", 100) == (20.0, 20.0)
    assert parse_commission("", 100) == (None, None)
    ok = score_product(AFF_ITEMS[0])
    assert ok["status"] == AFF_PASS and ok["total"] >= 17
    unknown = score_product(AFF_ITEMS[1])       # คะแนนถึง แต่ยังไม่รู้ค่าคอม → ให้ CEO เช็ก
    assert unknown["status"] == AFF_CHECK
    bad = score_product(AFF_ITEMS[2])
    assert bad["status"] == AFF_FAIL and bad["reasons"]
    low_comm = score_product({**AFF_ITEMS[0], "commission": "10 บาท", "price": 500})  # 2% และ 10 บาท
    assert low_comm["status"] == AFF_FAIL
    assert with_disclosure("ดีมาก") == "ดีมาก #ค่าคอม #Ad"
    assert with_disclosure("x #Ad #ค่าคอม") == "x #Ad #ค่าคอม"


def test_affiliate_cron_writes_pipeline_and_pushes(ledger):
    line = FakeLine()
    claude = FakeClaude([as_json(AFF_ITEMS), as_json(AFF_ITEMS)])
    team = Team(claude, ledger, cfg())
    client = TestClient(build_app(team, line, cfg()))
    dry = client.get("/cron/affiliate?key=cron&dry=1")
    assert dry.status_code == 200 and not ledger.pipeline("Affiliate") and not line.sent
    r = client.get("/cron/affiliate?key=cron")
    assert r.status_code == 200 and "ที่ตักน้ำแข็งพับได้" in r.text and "เป้าสัปดาห์นี้" in r.text
    rows = ledger.pipeline("Affiliate")
    assert len(rows) == 3 and all("#ค่าคอม" in r["caption"] and "#Ad" in r["caption"] for r in rows)
    assert claude.calls[0]["tools"][0]["type"] == "web_search_20260209"
    assert line.sent[0][0] == "push" and line.sent[0][1] == "G1"
    # CEO ใส่ค่าคอมจริงจากแอป → คำนวณคะแนนใหม่
    check = next(r for r in rows if r["status"] == AFF_CHECK)
    out = team.handle(f"ค่าคอม {check['id']} 10% รีวิว 4.7", "U_CEO", "G1", True)
    assert "ผ่าน" in out and ledger.pipeline("Affiliate")[1]["status"] == AFF_PASS
    assert "ทำคลิปแล้ว" in team.handle(f"ถ่ายแล้ว {check['id']}", "U_CEO", "G1", True)
    assert team.handle(f"ถ่ายแล้ว {check['id']}", "U_X", "G1", True) is None


SALES_ITEMS = [
    {"business": "อนุบาลบ้านดอกไม้", "type": "โรงเรียนอนุบาล", "area": "นนทบุรี", "contact": "เพจ fb.com/x",
     "source": "https://example.com/school", "offer": "PAVNO Learn", "score": 9, "reason": "มีชั้นเตรียมอนุบาล",
     "draft": "สวัสดีครับ ...\nหากไม่สะดวกรับข้อมูล แจ้งได้เลยครับ จะไม่ติดต่ออีก", "next_step": "ส่งตัวอย่าง PDF"},
    {"business": "ร้านกาแฟ A", "type": "ร้านอาหาร", "source": "https://example.com/cafe", "offer": "พนักงาน AI LINE",
     "score": 6, "draft": ""},
    {"business": "ไม่มีที่มา", "source": "", "draft": "x"},
]


def test_sales_agent_needs_ceo_approval(ledger):
    team = Team(FakeClaude([as_json(SALES_ITEMS)]), ledger, cfg())
    text = team.pipes.run_sales()
    rows = ledger.pipeline("Sales")
    assert len(rows) == 2                      # รายที่ไม่มีแหล่งที่มาถูกตัดทิ้ง
    assert rows[0]["status"] == LEAD_WAIT and "อนุมัติลีด" in text
    lead = rows[0]["id"]
    assert team.handle(f"อนุมัติลีด {lead}", "U_X", "G1", True) is None   # คนอื่นอนุมัติไม่ได้
    assert "อนุบาลบ้านดอกไม้" in team.handle("ลีด", "U_CEO", "U_CEO", False)
    out = team.handle(f"อนุมัติลีด {lead}", "U_CEO", "G1", True)
    assert "คัดลอกข้อความนี้ไปส่งเอง" in out and "จะไม่ติดต่ออีก" in out
    assert ledger.pipeline("Sales")[0]["status"] == LEAD_OK
    out = team.handle(f"ตอบกลับ {lead} สนใจ ขอราคา", "U_CEO", "G1", True)
    assert "🔔" in out and ledger.pipeline("Sales")[0]["status"] == LEAD_REPLY
    summary = team.pipes.sales_summary()
    assert "ลีดใหม่วันนี้: 2" in summary and "สนใจ ขอราคา" in summary and "ลีด 2/30" in summary


def test_stranger_message_becomes_lead_and_alerts_ceo(ledger):
    line = FakeLine()
    team = Team(FakeClaude([]), ledger, cfg())
    client = TestClient(build_app(team, line, cfg()))
    body = json.dumps({"events": [{"type": "message", "replyToken": "r",
                                   "source": {"type": "user", "userId": "U_SHOP"},
                                   "message": {"type": "text", "text": "สนใจบอท LINE ค่ะ"}}]}).encode()
    assert client.post("/callback", content=body, headers={"x-line-signature": line_sig(body)}).status_code == 200
    assert line.sent[0] == ("push", "U_CEO", line.sent[0][2]) and "สนใจบอท LINE" in line.sent[0][2]
    assert line.sent[1][0] == "reply" and "ขอบคุณที่ติดต่อ" in line.sent[1][2]
    lead = ledger.pipeline("Sales")[0]
    assert lead["status"] == LEAD_INBOUND and "U_SHOP" in lead["contact"]


def test_job_error_alerts_ceo(ledger):
    class Broken:
        def create(self, **body):
            raise RuntimeError("credit balance is too low")
    line = FakeLine()
    client = TestClient(build_app(Team(Broken(), ledger, cfg()), line, cfg()))
    r = client.get("/cron/sales?key=cron")
    assert r.status_code == 500
    assert line.sent == [("push", "U_CEO", line.sent[0][2])] and "credit balance" in line.sent[0][2]
    assert client.get("/cron/affiliate?key=nope").status_code == 403


# ------------------------------------------------------------------ Facebook posts (Ami)

from app.facebook import APPROVED, POSTED, REJECTED, SCHEDULED, WAIT, Social, load_drafts, parse_when, view_key


class FakePage:
    def __init__(self, ready=True):
        self.ready = ready
        self.calls = []

    def post(self, message, images, publish_at):
        self.calls.append((message, images, publish_at))
        return f"PAGE_{len(self.calls)}"


def _draft(days_ahead, title="หัวข้อ", product="thai-abc"):
    d = (today() + timedelta(days=days_ahead)).isoformat()
    return {"date": d, "time": "19:30", "product": product, "title": title, "text": f"ข้อความ {title}",
            "images": ["https://www.pavnodigital.com/assets/products/thai-abc-page.jpg"]}


def test_bundled_drafts_are_valid():
    posts = load_drafts()
    assert len(posts) >= 14
    for p in posts:
        assert p["text"].strip() and p["images"] and all(u.startswith("https://") for u in p["images"])
        assert "pavnodigital.com/books/?product=" in p["text"]
        parse_when(p["date"], p["time"], "Asia/Bangkok")


def test_parse_when_formats():
    a = parse_when("2026-12-04", "19:30", "Asia/Bangkok")
    assert parse_when("4/12/2026", "19:30:00", "Asia/Bangkok") == a
    assert parse_when("2026-12-04", 0.8125, "Asia/Bangkok") == a  # 19:30 เป็นเศษส่วนของวันจากชีต


def test_import_is_idempotent_and_overview_has_link(ledger):
    s = Social(ledger, cfg(PUBLIC_BASE_URL="https://bot.example"), FakePage())
    assert len(s.import_drafts([_draft(3), _draft(4, "สอง")])) == 2
    assert s.import_drafts([_draft(3), _draft(4, "สอง")]) == []
    text = s.overview()
    assert "รออนุมัติ 2" in text and f"https://bot.example/fb/drafts?k={view_key('cron')}" in text


def test_approve_schedules_only_approved_posts(ledger):
    page = FakePage()
    s = Social(ledger, cfg(), page)
    a, b = s.import_drafts([_draft(3, "หนึ่ง"), _draft(4, "สอง")])
    out = s.command(f"อนุมัติโพสต์ {a['id']}")
    assert "อนุมัติ 1 โพสต์" in out and len(page.calls) == 1
    msg, imgs, when = page.calls[0]
    assert msg == "ข้อความ หนึ่ง" and imgs[0].endswith("thai-abc-page.jpg") and when.hour == 19 and when.minute == 30
    rows = {r["id"]: r for r in ledger.pipeline("Facebook")}
    assert rows[a["id"]]["status"] == SCHEDULED and rows[a["id"]]["fb_id"] == "PAGE_1"
    assert rows[b["id"]]["status"] == WAIT
    assert "ตั้งเวลาแล้ว" in s.command(f"อนุมัติโพสต์ {a['id']}")  # อนุมัติซ้ำไม่โพสต์ซ้ำ
    assert len(page.calls) == 1


def test_approve_all_without_page_waits_then_schedules(ledger):
    s = Social(ledger, cfg(), FakePage(ready=False))
    s.import_drafts([_draft(3, "หนึ่ง"), _draft(4, "สอง")])
    assert "ยังไม่ได้เชื่อมเพจ" in s.command("อนุมัติโพสต์ทั้งหมด")
    assert {r["status"] for r in ledger.pipeline("Facebook")} == {APPROVED}
    s.page = FakePage()
    out = s.command("ตั้งเวลาโพสต์")
    assert out.count("✅") == 2 and len(s.page.calls) == 2


def test_past_far_reject_edit_and_move(ledger):
    page = FakePage()
    s = Social(ledger, cfg(), page)
    past, far, ok = s.import_drafts([_draft(-1, "อดีต"), _draft(40, "ไกล"), _draft(2, "แก้")])
    out = s.command(f"อนุมัติโพสต์ {past['id']} {far['id']}")
    assert "เลยเวลาโพสต์แล้ว" in out and "ไกลเกิน 29 วัน" in out and not page.calls
    assert {r["status"] for r in ledger.pipeline("Facebook") if r["id"] != ok["id"]} == {APPROVED}
    new_day = (today() + timedelta(days=5)).isoformat()
    assert "เลื่อน" in s.command(f"เลื่อนโพสต์ {past['id']} {new_day} 12:00")
    assert "✅" in s.command("ตั้งเวลาโพสต์") and page.calls[-1][2].hour == 12
    assert "กลับไปรออนุมัติ" in s.command(f"แก้โพสต์ {ok['id']} ข้อความใหม่ทั้งโพสต์")
    assert REJECTED in s.command(f"ไม่อนุมัติโพสต์ {ok['id']}")
    row = next(r for r in ledger.pipeline("Facebook") if r["id"] == ok["id"])
    assert row["text"] == "ข้อความใหม่ทั้งโพสต์" and row["status"] == REJECTED


def test_post_now_when_time_is_close(ledger):
    page = FakePage()
    s = Social(ledger, cfg(), page)
    now = datetime.now(ZoneInfo("Asia/Bangkok")) + timedelta(minutes=5)
    r = s.import_drafts([{**_draft(0, "ด่วน"), "date": now.date().isoformat(), "time": now.strftime("%H:%M")}])[0]
    s.command(f"อนุมัติโพสต์ {r['id']}")
    assert page.calls[0][2] is None
    assert ledger.pipeline("Facebook")[0]["status"] == POSTED


def test_line_commands_are_ceo_only_and_accept_ami_prefix(ledger):
    team = Team(FakeClaude([]), ledger, cfg())
    team.social.page = FakePage()
    team.social.import_drafts([_draft(3)])
    assert team.handle("โพสต์", "U_OTHER", "U_OTHER", is_group=False) is None  # ไม่ใช่ทีม
    out = team.handle("Ami อนุมัติโพสต์ทั้งหมด", "U_CEO", "U_CEO", is_group=False)
    assert out.startswith("Ami: อนุมัติ 1 โพสต์") and len(team.social.page.calls) == 1


def test_drafts_page_needs_key_and_escapes_html(ledger):
    line = FakeLine()
    team = Team(FakeClaude([]), ledger, cfg())
    team.social.import_drafts([{**_draft(3, "<script>x</script>")}])
    client = TestClient(build_app(team, line, cfg()))
    assert client.get("/fb/drafts?k=wrong").status_code == 403
    r = client.get(f"/fb/drafts?k={view_key('cron')}")
    assert r.status_code == 200 and "&lt;script&gt;" in r.text and "<script>x" not in r.text
    assert "อนุมัติโพสต์ FB" in r.text


def test_daily_cron_imports_and_reminds_ceo(ledger):
    line = FakeLine()
    team = Team(FakeClaude(["ok"]), ledger, cfg())
    team.social.page = FakePage(ready=False)
    client = TestClient(build_app(team, line, cfg()))
    assert client.get("/cron/daily?key=cron").status_code == 200
    ami = [m for m in line.sent if m[2].startswith("Ami:")]
    assert ami and ami[0][1] == "U_CEO" and "รออนุมัติทั้งหมด" in ami[0][2]
    assert len(ledger.pipeline("Facebook")) == len(load_drafts())

# ------------------------------------------------------------------ Amulet999 -> สมุดบัญชีรถและบ้าน

from app.amulet import SOURCE as AMULET_SOURCE, TX_HEAD as CARHOME_HEAD, WALLET as AMULET_WALLET
from app.amulet import AmuletBook, _CsvBook


@pytest.fixture
def amulet(tmp_path):
    return AmuletBook(_CsvBook(str(tmp_path / "carhome")))


def test_amulet_row_matches_finance_app(amulet, tmp_path):
    """แถวที่บอทเขียนต้องตรง 12 คอลัมน์ของแท็บ รายการ ในแอปบัญชีรถและบ้าน และแอปแก้/ลบได้"""
    r = amulet.add("income", "ขายพระเครื่อง", 597, "เหรียญหลวงปู่ทวด 3 องค์ โอน", on_date="2026-12-18")
    with open(tmp_path / "carhome" / "รายการ.csv", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    assert rows[0] == CARHOME_HEAD and len(rows[1]) == 12
    row = rows[1]
    assert row[0] == r["id"] and row[0].startswith("t") and len(row[0]) == 13  # แอปรับ ^t[a-z0-9]{6,20}$
    assert row[1:7] == ["2026-12-18", "รายรับ", AMULET_WALLET, "", "ขายพระเครื่อง", "597.0"]
    assert row[8] == "เหรียญหลวงปู่ทวด 3 องค์ โอน" and row[11] == AMULET_SOURCE


def test_amulet_rejects_bad_category_and_duplicates(amulet):
    with pytest.raises(ValueError, match="ขายพระเครื่อง"):
        amulet.add("income", "ขายรถมือสอง", 249, "ผิดหมวด")
    with pytest.raises(ValueError):
        amulet.add("expense", "ค่ายิง Ads พระเครื่อง", 0, "ศูนย์บาท")
    amulet.add("expense", "ค่ายิง Ads พระเครื่อง", 200, "แอดเหรียญ 18 ธ.ค.")
    with pytest.raises(ValueError, match="บันทึกไปแล้ว"):
        amulet.add("expense", "ค่ายิง Ads พระเครื่อง", 200, "แอดเหรียญ 18 ธ.ค.")


def test_amulet_summary_only_counts_amulet_wallet(amulet):
    amulet.add("income", "ขายพระเครื่อง", 1245, "COD 5 องค์")
    amulet.add("expense", "ค่าส่ง/กล่องพระ", 320, "8 กล่อง")
    # รายการของกระเป๋าอื่น (รถ) ที่แอปบันทึกไว้ ต้องไม่ถูกนับ
    amulet.b.append("รายการ", ["tabc123456789", today().isoformat(), "รายรับ", "ธุรกิจรถยนต์", "",
                               "ขายรถมือสอง", 300000, "", "", "", "", "แอป"])
    s = amulet.summary(*period_range("this_month"))
    assert s["income"] == 1245 and s["expense"] == 320 and s["net"] == 925 and s["entries"] == 2


def test_amulet_missing_wallet_is_reported(tmp_path):
    book = _CsvBook(str(tmp_path / "c2"))
    with open(tmp_path / "c2" / "กระเป๋าเงิน.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([["กระเป๋าเงิน", "ยอดยกมา"], ["ธุรกิจรถยนต์", 0]])
    with pytest.raises(ValueError, match="ยังไม่มีกระเป๋า"):
        AmuletBook(book).add("income", "ขายพระเครื่อง", 199, "1 องค์")


def test_yuki_records_amulet_sale_via_line(ledger, amulet):
    claude = FakeClaude([("add_amulet_entry", {"kind": "income", "category": "ขายพระเครื่อง",
                                               "amount": 597, "note": "เหรียญ 3 องค์ โอน"}),
                         "บันทึกแล้วค่ะ"])
    team = Team(claude, ledger, cfg(), amulet=amulet)
    out = team.handle("Yuki ขายเหรียญ Amulet999 โอน 3 องค์ 597", "U_CEO", "U_CEO", False)
    assert out == "Yuki: บันทึกแล้วค่ะ"
    assert [e["amount"] for e in amulet.entries()] == [597]
    assert ledger.entries() == []  # ไม่ลงชีต PAVNO บัญชี
    tool_result = claude.calls[1]["messages"][-1]["content"][0]["content"]
    assert "สมุดบัญชีรถและบ้าน" in tool_result
    assert "597 บาท" in team.handle("สรุปพระ", "U_CEO", "U_CEO", False)


def test_amulet_book_is_ceo_only(ledger, amulet):
    claude = FakeClaude([("add_amulet_entry", {"kind": "income", "category": "ขายพระเครื่อง",
                                               "amount": 199, "note": "1 องค์"}), "ทำไม่ได้ค่ะ"])
    team = Team(claude, ledger, cfg(ALLOWED_USER_IDS=["U_CEO", "U_STAFF"]), amulet=amulet)
    team.handle("Yuki ขายพระ 199", "U_STAFF", "G1", True)
    assert amulet.entries() == []
    assert "เฉพาะ CEO" in team.handle("สรุปพระ", "U_STAFF", "U_STAFF", False)
