// Stripe Payment Links (สร้างเมื่อ 16 พ.ย. 2026) — ลิงก์สาธารณะสำหรับลูกค้า ไม่ใช่คีย์ลับ
// เพิ่ม/แก้ลิงก์ได้ที่นี่ที่เดียว สินค้าที่ไม่มีลิงก์จะยังแสดงปุ่มตะกร้าแบบเดิม
const PAY_LINKS = {
 'thai-abc': 'https://buy.stripe.com/5kQ3cu87dcVD2cg3RB5os07',
 'abc-tracing': 'https://buy.stripe.com/8x23cufzFg7PaIM5ZJ5os08',
 'hiragana': 'https://buy.stripe.com/aFa5kC87ddZH2cg87R5os09',
 'kanji-g1': 'https://buy.stripe.com/4gMcN4gDJaNv6swafZ5os0a',
 'chinese-60': 'https://buy.stripe.com/bJeaEW0ELaNvbMQ73N5os0b',
 'math-add': 'https://buy.stripe.com/00w6oG3QX1cVcQU1Jt5os0k',
 'math-sub': 'https://buy.stripe.com/14AbJ0fzF9Jr18cgEn5os0l',
 'math-mul': 'https://buy.stripe.com/7sY5kCbjp4p7aIM4VF5os0m',
 'math-div': 'https://buy.stripe.com/dRm9AS4V1f3L6swdsb5os0n',
 'math-bundle': 'https://buy.stripe.com/cNi00ibjp8Fn0481Jt5os0g',
 'coloring': 'https://buy.stripe.com/cNidR8bjp5tb4ko2Nx5os0h',
 'make10': 'https://buy.stripe.com/6oUdR85Z51cV6swewf5os0i'
};
function payLink(id){return Object.prototype.hasOwnProperty.call(PAY_LINKS,id)?PAY_LINKS[id]:''}
