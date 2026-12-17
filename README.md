# 📥 Video yuklovchi + 🎵 Qo'shiq topuvchi bot

Foydalanuvchi **Instagram, YouTube yoki TikTok** havolasini yuboradi, bot videoni yuklab, Telegram'ga tashlaydi.
Video ostida ikkita tugma bor:
- **🎵 Qo'shiqni topish**: Shazam orqali videodagi musiqani aniqlaydi. Qo'shiq nomi, ijrochisi, albom muqovasi va YouTube, Spotify, Apple Music, Shazam havolalarini chiqaradi.
- **🎧 MP3**: videoning ovozini MP3 qilib beradi (qo'shiq topilgan bo'lsa, fayl uning nomi bilan nomlanadi).

## ✨ Imkoniyatlar
- Instagram Reels va postlari (karuseldan birinchi video), YouTube (oddiy, Shorts), TikTok
- **Kesh:** bir marta yuklangan video keyingi safar hech kimga qayta yuklanmasdan bir zumda yuboriladi. Qo'shiq natijalari va MP3 ham keshlanadi.
- Videoning ostida «📥 @bot orqali yuklandi» yozuvi turadi: video qayerga forward qilinsa, bot ham shu yerda reklama bo'ladi
- Guruhlarda ham ishlaydi
- Til: o'zbek, rus, ingliz (Telegram sozlamasidan avtomatik)
- Himoyalar: spamdan (flood) himoya, bir foydalanuvchiga bir vaqtda bitta yuklash, serverda bir vaqtda ko'pi bilan 2 ta yuklash
- **Admin panel** (faqat admin ko'radi): `/stats`, `/admin`, `/broadcast`, `/ban`
- Statistika: jami foydalanuvchilar, bugun foydalanganlar, faollar (1, 7 va 30 kun), yangilar, guruhlar, platformalar bo'yicha yuklashlar, MP3, qo'shiq qidiruvlari va topilish foizi, xatolar
- Majburiy obuna (ixtiyoriy): `REQUIRED_CHANNELS=@kanal`

## ⚙️ Sozlamalar (Environment)
| Kalit | Majburiy | Izoh |
|---|---|---|
| `BOT_TOKEN` | ✅ | @BotFather bergan token |
| `ADMIN_IDS` | ✅ | admin Telegram ID raqami (bir nechta bo'lsa vergul bilan) |
| `DATABASE_URL` | ✅ | Neon Postgres havolasi |
| `REQUIRED_CHANNELS` | — | majburiy obuna kanallari |
| `INSTAGRAM_COOKIES` | — | Instagram serverni bloklasa: brauzerdan eksport qilingan cookies.txt (Netscape format) matni |
| `YOUTUBE_COOKIES` | — | YouTube uchun xuddi shunday |
| `MAX_PARALLEL` | — | bir vaqtdagi yuklashlar soni (standart 2) |

## 👥 Guruhlarda ishlashi uchun
@BotFather → `/setprivacy` → botni tanlang → **Disable**. Aks holda bot guruhdagi oddiy xabarlarni ko'rmaydi.

## 🔧 Agar YouTube yoki Instagram yuklash ishlamay qolsa
Platformalar tez-tez o'zgaradi, yt-dlp esa doim yangilanib turadi. Render'da **Manual Deploy → Clear build cache & deploy** bosing: bot yt-dlp'ning eng yangi versiyasini o'rnatadi.
Agar Instagram «yopiq» deb rad etaversa, `INSTAGRAM_COOKIES` qo'shing. Buning uchun alohida (asosiy bo'lmagan) Instagram akkauntidan foydalaning.

## 💻 Kompyuterda
```bash
pip install -r requirements.txt   # ffmpeg ham o'rnatilgan bo'lishi kerak
BOT_TOKEN=... ADMIN_IDS=... python main.py
python test_flow.py               # avtomatik testlar
```
