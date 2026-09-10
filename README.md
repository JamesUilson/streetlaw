# 🎓 Sertifikat boti

Telegram bot: foydalanuvchi ism-familiyasini yozib ro'yxatdan o'tadi va **QR kod,
sertifikat raqami hamda ismi tushirilgan** shaxsiy sertifikat oladi (PNG + PDF).
Butun boshqaruv — **bot ichidagi admin panel** orqali. Alohida web-server kerak emas.

---

## ✨ Imkoniyatlar

**Foydalanuvchi uchun**

* Ism-familiya kiritib ro'yxatdan o'tish (tasdiqlash bosqichi bilan — xato yozilmaydi)
* Sertifikat: **PNG** (to'liq sifat) + **PDF** (chop etishga tayyor)
* QR kod → `t.me/botingiz?start=ANF-2026-00001` → bot sertifikat haqiqiyligini tasdiqlaydi
* «📜 Mening sertifikatim» — istalgan vaqtda qayta olish
* «💬 Savol berish» — adminga savol yuborish, javob shu botga keladi

**Admin uchun (hammasi bot ichida)**

| Bo'lim | Nima qiladi |
|---|---|
| 📊 Statistika | Foydalanuvchilar / sertifikatlar / savollar (bugun, 7 kun, jami) |
| 🖼 Shablon | Sertifikat shablonini rasm sifatida yuklash, namunani ko'rish, shrift (.ttf) yuklash |
| 🎯 Joylashuv editori | Ism, raqam, QR, sana joyini **strelkalar bilan surish** — jonli preview |
| 📢 Majburiy kanallar | Kanal qo'shish/o'chirish, obunani avtomatik tekshirish |
| 💬 Savollar | Yangi savollarni ko'rish, javob berish, arxivlash |
| 👥 Foydalanuvchilar | CSV faylga eksport (Excel'da ochiladi) |
| 📨 Xabar yuborish | Barcha foydalanuvchilarga tarqatma xabar |
| ⚙️ Sozlamalar | Ro'yxatni ochish/yopish, majburiy obuna, 1 kishi = 1 sertifikat, PDF yoqish, raqam prefiksi, matnlar |

---

## 🎯 Joylashuv editori — eng muhim qism

Shablon yuklaganingizdan keyin **«🎯 Joylashuvni tahrirlash»** ni bosing.
Har bir element (ism / raqam / QR / sana / qo'shimcha matn) uchun alohida ekran ochiladi:

```
        ⬅️  ⬆️  ⬇️  ➡️        ← surish (har bosishda rasm yangilanadi)
   📏 Qadam: 25 px   🎯 Markazga
   ➖   🔠 120   ➕            ← shrift / QR o'lchami
   🎨 Rang   🅰 Shrift
   ↔️ markaz  ↕️ o'rta  🔡 Aa
   📐 Kenglik −  1600 px  📐 Kenglik +
   🔄 ↺  0°  🔄 ↻
   ⌨️ Koordinata   🔲 To'r: o'chiq
   🟢 Yoqilgan  🧪 Test  ♻️
```

Joylashtirishning **uchta usuli** bor — xato qilish deyarli imkonsiz:

1. **Strelkalar** — element 1 / 5 / 10 / 25 / 50 / 100 / 250 px qadam bilan suriladi,
   har bosishda preview darhol yangilanadi (Canva'dagi kabi ko'rib turasiz).
2. **Qo'lda koordinata** — chatga shunchaki `1200 800` deb yozing (X va Y piksel).
3. **To'r (grid)** — 🔲 tugmasini bosing, rasm ustida `A1 … P11` kataklari chiziladi.
   Chatga `F7` deb yozsangiz, element o'sha katak markaziga ko'chadi. Keyin strelkalar
   bilan aniqlik kiritasiz.

Qo'shimcha:

* **Kenglik (max width)** — ism belgilangan kenglikdan oshsa, shrift avtomatik kichrayadi.
  Ya'ni «Abdurahmonov Shohruhmirzo Jaloliddin o'g'li» ham ramkadan chiqib ketmaydi.
* **Tekislash** — chap / markaz / o'ng va yuqori / o'rta / past. Koordinata shu nuqtaga bog'lanadi.
* **Matn shabloni** — raqam va sana uchun ko'rinishni o'zingiz yozasiz:
  `№ {no}`, `Sertifikat raqami: {no}`, `{date}`, `{year}` yoki `{name}`.
* **Yangi shablon yuklasangiz** — mavjud koordinatalar yangi o'lchamga avtomatik
  proporsional moslashtiriladi.
* **🧪 Test** — to'liq o'lchamdagi namuna sertifikatni yuboradi (tarqatishdan oldin tekshirish uchun).

---

## 🚀 O'rnatish (alwaysdata)

### 1. Fayllarni yuklash

SSH orqali (yoki alwaysdata File manager bilan) `~/certbot/` papkasiga barcha fayllarni tashlang.

```bash
ssh <akkaunt>@ssh-<akkaunt>.alwaysdata.net
cd ~
unzip certbot.zip     # yoki fayllarni FTP orqali yuklang
cd certbot
```

### 2. Kutubxonalarni o'rnatish

```bash
python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt
```

> `pip` bo'lmasa: `python3 -m pip install --user -r requirements.txt`

### 3. Sozlash

```bash
cp config.json.example config.json
nano config.json
```

```json
{
  "BOT_TOKEN": "@BotFather bergan token",
  "ADMINS": [123456789],
  "TZ_OFFSET": 5
}
```

> **Admin ID ni qanday bilaman?** Botni ishga tushiring va unga `/id` deb yozing —
> bot sizning ID raqamingizni qaytaradi. Uni `ADMINS` ro'yxatiga qo'ying va botni qayta ishga tushiring.

### 4. Ishga tushirish

```bash
./venv/bin/python bot.py
```

### 5. Doimiy ishlashi uchun (alwaysdata Program)

alwaysdata panelida: **Advanced → Programs → Add a program**

| Maydon | Qiymat |
|---|---|
| Command | `/home/<akkaunt>/certbot/venv/bin/python /home/<akkaunt>/certbot/bot.py` |
| Working directory | `/home/<akkaunt>/certbot` |
| Type | Daemon / Always running |

Saqlaganingizdan keyin bot 24/7 ishlaydi va qulasa avtomatik qayta ishga tushadi.

> **Muhim:** botni faqat **bitta** joyda ishga tushiring. Ikki nusxa bir vaqtda
> ishlasa, Telegram `Conflict` xatosini beradi.

---

## 🪶 Nega serverga yuk tushmaydi

* **Long polling** — web-server, domen, SSL, port kerak emas. Bitta jarayon (process).
* **SQLite** — tashqi baza (PostgreSQL/MySQL) kerak emas, bitta fayl: `data/certbot.db`.
* **file_id keshi** — bir marta yaratilgan sertifikat Telegram serverida saqlanadi.
  Foydalanuvchi qayta so'raganda rasm **qaytadan chizilmaydi**, faqat `file_id` yuboriladi.
* **Rasm diskda saqlanmaydi** — sertifikat xotirada yaratilib, darhol yuboriladi.
  Diskda faqat shablon (1 ta fayl) va baza qoladi.
* **Og'ir ishlar alohida oqimda** — rasm chizish `asyncio.to_thread` orqali ketadi,
  shu payt bot boshqa xabarlarga javob beraveradi.
* **Shablon 4000 px dan katta bo'lsa avtomatik kichraytiriladi** (sifat yetarli, tezlik yuqori).
* Preview rasm 1000 px, JPEG 82% — editor tez ishlaydi, trafik kam.

O'lchamlar: RAM ≈ 60–90 MB, 1000 ta sertifikat ≈ 1 MB baza. Preview chizish ≈ 0.09 sekund.

---

## 📁 Fayllar

```
certbot/
├── bot.py              # ishga tushirish nuqtasi
├── config.py           # sozlamalar (config.json / muhit o'zgaruvchilari)
├── db.py               # SQLite baza
├── render.py           # sertifikat chizish (Pillow + QR)
├── editor.py           # vizual joylashuv editori
├── admin_handlers.py   # admin panel
├── user_handlers.py    # foydalanuvchi qismi
├── keyboards.py        # tugmalar
├── texts.py            # barcha matnlar (o'zgartirish oson)
├── utils.py            # yordamchi funksiyalar
├── fonts/              # shriftlar (.ttf) — admin panel orqali qo'shiladi
├── tools/
│   └── demo_template.py  # test uchun namunaviy shablon yaratadi
└── data/               # avtomatik yaratiladi
    ├── certbot.db
    └── templates/
```

---

## 🧪 Tez sinash

Shablon tayyor bo'lmasa, namunaviy shablon yaratib olishingiz mumkin:

```bash
./venv/bin/python tools/demo_template.py
```

Hosil bo'lgan `data/templates/demo.png` faylini admin panelda «📤 Shablon yuklash»
orqali yuborsangiz, bot darhol ishlaydi.

---

## ❓ Tez-tez uchraydigan savollar

**Majburiy obuna ishlamayapti**
Bot kanalda **admin** bo'lishi shart. Kanal qo'shishda bot buni tekshiradi.

**Shrift o'zbek harflarini (ў, қ, ғ, ҳ) ko'rsatmayapti**
Kiril alifbosini qo'llab-quvvatlaydigan shrift yuklang (masalan, DejaVuSans — allaqachon ichida bor).
Yangi shrift: admin panel → 🖼 Shablon → 🔤 Shrift yuklash.

**Sertifikat raqamini o'zgartirmoqchiman**
⚙️ Sozlamalar → 🔢 Raqam prefiksi (`ANF` → `ANF-2026-00001`) va #️⃣ Boshlang'ich raqam.

**Eski sertifikatlar shablon o'zgargach nima bo'ladi?**
Kesh tozalanadi — foydalanuvchi qayta so'rasa, **yangi shablon** bilan chiziladi,
raqami esa o'zgarmaydi.
