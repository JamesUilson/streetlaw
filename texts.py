# -*- coding: utf-8 -*-
"""Bot matnlari (o'zbek tilida)."""

BTN_GET_CERT = "🎓 Sertifikat olish"
BTN_MY_CERT = "📜 Mening sertifikatim"
BTN_ASK = "💬 Savol berish"
BTN_ABOUT = "ℹ️ Bot haqida"
BTN_ADMIN = "🛠 Admin panel"
BTN_CANCEL = "❌ Bekor qilish"

ASK_NAME = (
    "✍️ <b>Ism va familiyangizni</b> to'liq yozing.\n\n"
    "Namuna: <code>Baxtiyor Baxodirov</code>\n"
    "<i>Diqqat: sertifikatga aynan shu ko'rinishda yoziladi.</i>"
)
NAME_TOO_SHORT = "❗️ Ism familiya juda qisqa. Kamida 5 ta belgi bo'lsin."
NAME_TOO_LONG = "❗️ Juda uzun. 60 ta belgidan oshmasin."
NAME_BAD = "❗️ Faqat harflardan foydalaning va ism hamda familiyani yozing."
CONFIRM_NAME = (
    "Sertifikatga quyidagicha yoziladi:\n\n"
    "👤 <b>{name}</b>\n\n"
    "To'g'rimi?"
)
NO_TEMPLATE = (
    "⚠️ Hozircha sertifikat shabloni yuklanmagan.\n"
    "Iltimos, keyinroq urinib ko'ring."
)
REG_CLOSED = "⛔️ Ro'yxatdan o'tish vaqtincha to'xtatilgan."
GENERATING = "⏳ Sertifikat tayyorlanmoqda..."
SUB_REQUIRED = (
    "📢 Davom etish uchun quyidagi kanal(lar)ga a'zo bo'ling,\n"
    "so'ng <b>«✅ Tekshirish»</b> tugmasini bosing."
)
SUB_NOT_YET = "❗️ Siz hali barcha kanallarga a'zo bo'lmadingiz."
SUB_OK = "✅ Rahmat! Endi davom etishingiz mumkin."
NO_CERT_YET = "Sizda hali sertifikat yo'q. «🎓 Sertifikat olish» tugmasini bosing."
ASK_QUESTION = "💬 Savolingizni yozib yuboring. Admin javob berganida xabar keladi."
QUESTION_SENT = "✅ Savolingiz qabul qilindi. Tez orada javob beramiz."
QUESTION_TOO_SHORT = "❗️ Savol juda qisqa. Batafsilroq yozing."
ANSWER_TO_USER = "💬 <b>Savolingizga javob:</b>\n\n<i>{q}</i>\n\n✅ {a}"
ABOUT = (
    "🤖 Bu bot orqali ro'yxatdan o'tib, ismingiz yozilgan shaxsiy sertifikat olasiz.\n\n"
    "Har bir sertifikatda noyob raqam va QR kod bo'ladi — QR kod orqali sertifikat "
    "haqiqiyligini tekshirish mumkin."
)
CANCELLED = "Bekor qilindi."
CERT_CAPTION = (
    "🎓 <b>Sertifikat</b>\n\n"
    "👤 {name}\n"
    "🔢 Raqam: <code>{no}</code>\n"
    "📅 Sana: {date}"
)
VERIFY_OK = (
    "✅ <b>Sertifikat haqiqiy</b>\n\n"
    "👤 {name}\n"
    "🔢 Raqam: <code>{no}</code>\n"
    "📅 Berilgan sana: {date}"
)
VERIFY_FAIL = "❌ Bunday raqamli sertifikat topilmadi."
NOT_ADMIN = "⛔️ Sizda ruxsat yo'q."
