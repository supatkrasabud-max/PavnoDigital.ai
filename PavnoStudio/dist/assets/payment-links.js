// Stripe Payment Links (สร้างเมื่อ 16 พ.ย. 2026) — ลิงก์สาธารณะสำหรับลูกค้า ไม่ใช่คีย์ลับ
// เพิ่ม/แก้ลิงก์ได้ที่นี่ที่เดียว สินค้าที่ไม่มีลิงก์จะยังแสดงปุ่มตะกร้าแบบเดิม
const PAY_LINKS = {
 'thai-abc': 'https://buy.stripe.com/5kQ5kCfzF1cVbMQ9bV5os0o',
 'abc-tracing': 'https://buy.stripe.com/7sY28qevB5tb7wAfAj5os0p',
 'hiragana': 'https://buy.stripe.com/aFafZg3QXdZH4ko73N5os0s',
 'kanji-g1': 'https://buy.stripe.com/cNi28qafl7BjbMQ9bV5os0t',
 'chinese-60': 'https://buy.stripe.com/cNi9AS0ELaNv7wA0Fp5os0r',
 'math-add': 'https://buy.stripe.com/00w6oG3QX1cVcQU1Jt5os0k',
 'math-sub': 'https://buy.stripe.com/14AbJ0fzF9Jr18cgEn5os0l',
 'math-mul': 'https://buy.stripe.com/7sY5kCbjp4p7aIM4VF5os0m',
 'math-div': 'https://buy.stripe.com/dRm9AS4V1f3L6swdsb5os0n',
 'math-bundle': 'https://buy.stripe.com/cNi00ibjp8Fn0481Jt5os0g',
 'coloring': 'https://buy.stripe.com/14A4gyevBf3L4ko2Nx5os0q',
 'make10': 'https://buy.stripe.com/6oUdR85Z51cV6swewf5os0i'
};
function payLink(id){return Object.prototype.hasOwnProperty.call(PAY_LINKS,id)?PAY_LINKS[id]:''}
