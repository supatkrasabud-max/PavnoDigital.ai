"""สมุดบัญชี "บัญชีรถและบ้าน" (Apps Script FinanceApp) เฉพาะกระเป๋า ธุรกิจพระเครื่อง (Amulet999)

Yuki เขียนแถวลงแท็บ "รายการ" ของชีตเดียวกับแอป ในรูปแบบเดียวกับที่แอปบันทึกเอง
(ID ขึ้นต้นด้วย t ตามด้วยตัวอักษร 12 ตัว แอปจึงแก้/ลบรายการที่บอทบันทึกได้ตามปกติ)
คอลัมน์ "ที่มา" ใส่ว่า "LINE Yuki" เพื่อแยกว่ารายการไหนมาจากบอท

ใช้งานจริง: ตั้ง CARHOME_SHEET_ID และแชร์ชีตให้อีเมล service account เดียวกับ "PAVNO บัญชี" เป็น Editor
"""
from __future__ import annotations

import csv
import json
import os
import threading
import uuid
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from .ledger import num

WALLET = "ธุรกิจพระเครื่อง (Amulet999)"
SOURCE = "LINE Yuki"
TX_TAB, WALLET_TAB, CAT_TAB = "รายการ", "กระเป๋าเงิน", "หมวดหมู่"
TX_HEAD = ["ID", "วันที่", "ประเภท", "กระเป๋าเงิน", "โอนเข้ากระเป๋า", "หมวดหมู่", "ยอดเงิน",
           "ทะเบียนรถ", "บันทึกช่วยจำ", "สลิป", "บันทึกเมื่อ", "ที่มา"]
TYPES = {"income": "รายรับ", "expense": "รายจ่าย"}
# หมวดที่เจ้าของเพิ่มไว้ในแอป (ใช้เมื่ออ่านแท็บหมวดหมู่ไม่ได้)
DEFAULT_CATS = {
    "รายรับ": ["ขายพระเครื่อง", "ค่าส่งที่ลูกค้าจ่าย (พระ)"],
    "รายจ่าย": ["ซื้อพระเข้าสต๊อก", "ค่ายิง Ads พระเครื่อง", "ค่าส่ง/กล่องพระ", "ค่าใช้จ่ายพระเครื่องอื่นๆ"],
}
DUP_WINDOW = timedelta(minutes=10)


class NotConfigured(Exception):
    pass


class _CsvBook:
    """ทดสอบในเครื่อง: เก็บแต่ละแท็บเป็นไฟล์ CSV"""

    def __init__(self, folder: str):
        self.folder = folder
        os.makedirs(folder, exist_ok=True)
        self._lock = threading.Lock()
        seed = {TX_TAB: [TX_HEAD], WALLET_TAB: [["กระเป๋าเงิน", "ยอดยกมา"], [WALLET, 0]],
                CAT_TAB: [["ประเภท", "หมวดหมู่", "ใช้กับ", "กลุ่ม"]]
                + [[t, c, "ทั้งหมด", "ทั่วไป"] for t, cs in DEFAULT_CATS.items() for c in cs]}
        for tab, rows in seed.items():
            path = self._path(tab)
            if not os.path.exists(path):
                with open(path, "w", newline="", encoding="utf-8") as f:
                    csv.writer(f).writerows(rows)

    def _path(self, tab: str) -> str:
        return os.path.join(self.folder, f"{tab}.csv")

    def rows(self, tab: str) -> list[list]:
        with self._lock, open(self._path(tab), newline="", encoding="utf-8") as f:
            return list(csv.reader(f))[1:]

    def append(self, tab: str, values: list) -> None:
        with self._lock, open(self._path(tab), "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(values)


class _SheetsBook:
    """ชีตของแอป "บัญชีรถและบ้าน" ผ่าน service account (ไม่สร้างแท็บเอง แอปเป็นคนสร้าง)"""

    def __init__(self, sheet_id: str, service_account_json: str):
        import gspread  # noqa: import เฉพาะตอนใช้งานจริง
        gc = gspread.service_account_from_dict(json.loads(service_account_json))
        self.book = gc.open_by_key(sheet_id)

    def rows(self, tab: str) -> list[list]:
        values = self.book.worksheet(tab).get_all_values(
            value_render_option="UNFORMATTED_VALUE", date_time_render_option="FORMATTED_STRING")
        return values[1:]

    def append(self, tab: str, values: list) -> None:
        self.book.worksheet(tab).append_row(values, value_input_option="USER_ENTERED",
                                            table_range="A1")


def _cell_date(v) -> str:
    """วันที่จากชีตอาจเป็นข้อความ yyyy-MM-dd หรือเลขวันแบบ serial ของ Sheets"""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return (date(1899, 12, 30) + timedelta(days=int(v))).isoformat()
    return str(v)[:10]


class AmuletBook:
    def __init__(self, book, tz: str = "Asia/Bangkok"):
        self.b = book
        self.tz = tz

    # ---- หมวดและกระเป๋า
    def categories(self) -> dict[str, list[str]]:
        """หมวดของธุรกิจพระจากแท็บหมวดหมู่ของแอป (ชื่อที่มีคำว่า พระ) ถ้าไม่มีใช้ค่าเริ่มต้น"""
        found: dict[str, list[str]] = {"รายรับ": [], "รายจ่าย": []}
        try:
            for r in self.b.rows(CAT_TAB):
                if len(r) >= 2 and r[0] in found and ("พระ" in str(r[1]) or str(r[1]) in DEFAULT_CATS[r[0]]):
                    found[r[0]].append(str(r[1]).strip())
        except Exception:  # noqa: อ่านแท็บหมวดไม่ได้ ใช้ค่าเริ่มต้น
            pass
        return {t: (found[t] or DEFAULT_CATS[t]) for t in found}

    def _check_wallet(self) -> None:
        names = {str(r[0]).strip() for r in self.b.rows(WALLET_TAB) if r}
        if WALLET not in names:
            raise ValueError(f"ยังไม่มีกระเป๋า \"{WALLET}\" ในสมุดบัญชีรถและบ้าน ให้เพิ่มในหน้า ตั้งค่า ของแอปก่อน")

    # ---- บันทึก
    def add(self, kind: str, category: str, amount: float, note: str = "",
            on_date: str | None = None) -> dict:
        if kind not in TYPES:
            raise ValueError("kind ต้องเป็น income (รายรับ) หรือ expense (รายจ่าย)")
        typ = TYPES[kind]
        amount = round(float(amount), 2)
        if not (0 < amount <= 1e9):
            raise ValueError("จำนวนเงินต้องมากกว่า 0")
        category = (category or "").strip()
        allowed = self.categories()[typ]
        if category not in allowed:
            raise ValueError(f"หมวด {typ} ของพระเครื่องต้องเป็นหนึ่งใน: {', '.join(allowed)}")
        now = datetime.now(ZoneInfo(self.tz))
        d = on_date or now.date().isoformat()
        try:
            date.fromisoformat(d)
        except ValueError:
            raise ValueError("วันที่ต้องเป็นรูปแบบ YYYY-MM-DD")
        note = " ".join(str(note or "").split())[:500]
        if note[:1] in "=+@":  # กันชีตตีความเป็นสูตร (แบบเดียวกับแอป)
            note = "'" + note
        self._check_wallet()
        for r in self.entries():  # กันบันทึกซ้ำเมื่อส่งข้อความเดิมซ้ำ
            if (r["source"] == SOURCE and r["date"] == d and r["type"] == typ and r["category"] == category
                    and r["amount"] == amount and r["note"] == note and r["created"]
                    and now.replace(tzinfo=None) - r["created"] < DUP_WINDOW):
                raise ValueError(f"รายการนี้เพิ่งบันทึกไปแล้ว (#{r['id']}) ไม่บันทึกซ้ำ")
        row = {"id": "t" + uuid.uuid4().hex[:12], "date": d, "type": typ, "category": category,
               "amount": amount, "note": note, "created": now.strftime("%Y-%m-%d %H:%M:%S")}
        self.b.append(TX_TAB, [row["id"], d, typ, WALLET, "", category, amount, "", note, "",
                               row["created"], SOURCE])
        return row

    # ---- อ่าน
    def entries(self, start: date | None = None, end: date | None = None) -> list[dict]:
        out = []
        for r in self.b.rows(TX_TAB):
            r = list(r) + [""] * (len(TX_HEAD) - len(r))
            if str(r[3]).strip() != WALLET or r[2] not in TYPES.values():
                continue
            try:
                d = date.fromisoformat(_cell_date(r[1]))
            except ValueError:
                continue
            if (start and d < start) or (end and d > end):
                continue
            try:
                created = datetime.fromisoformat(str(r[10])[:19])
            except ValueError:
                created = None
            out.append({"id": str(r[0]), "date": d.isoformat(), "type": r[2], "category": str(r[5]),
                        "amount": num(r[6]), "note": str(r[8]), "created": created, "source": str(r[11])})
        return out

    def summary(self, start: date, end: date) -> dict:
        rows = self.entries(start, end)
        by: dict[str, dict[str, float]] = {"รายรับ": {}, "รายจ่าย": {}}
        for r in rows:
            by[r["type"]][r["category"]] = round(by[r["type"]].get(r["category"], 0) + r["amount"], 2)
        income = round(sum(by["รายรับ"].values()), 2)
        expense = round(sum(by["รายจ่าย"].values()), 2)
        return {"wallet": WALLET, "start": start.isoformat(), "end": end.isoformat(),
                "income": income, "income_by_category": by["รายรับ"],
                "expense": expense, "expense_by_category": by["รายจ่าย"],
                "net": round(income - expense, 2), "entries": len(rows)}


def format_amulet(s: dict, title: str) -> str:
    from .ledger import baht
    lines = [f"📿 {title}", f"กระเป๋า {s['wallet']}", f"ช่วง {s['start']} ถึง {s['end']}", "",
             f"รายรับ: {baht(s['income'])}"]
    lines += [f"  • {c}: {baht(v)}" for c, v in sorted(s["income_by_category"].items(), key=lambda x: -x[1])]
    lines.append(f"รายจ่าย: {baht(s['expense'])}")
    lines += [f"  • {c}: {baht(v)}" for c, v in sorted(s["expense_by_category"].items(), key=lambda x: -x[1])]
    lines.append(f"สุทธิ: {baht(s['net'])} ({s['entries']} รายการ)")
    return "\n".join(lines)


def make_amulet_book(settings) -> AmuletBook:
    if settings.LEDGER_BACKEND == "sheets":
        if not settings.CARHOME_SHEET_ID:
            raise NotConfigured("ยังไม่ได้ตั้ง CARHOME_SHEET_ID (รหัสชีตของสมุดบัญชีรถและบ้าน)")
        book = _SheetsBook(settings.CARHOME_SHEET_ID, settings.GOOGLE_SERVICE_ACCOUNT_JSON)
    else:
        book = _CsvBook(os.path.join(settings.CSV_DIR, "carhome"))
    return AmuletBook(book, settings.TIMEZONE)
