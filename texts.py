LANGS = {"uz": "🇺🇿 O'zbekcha", "ru": "🇷🇺 Русский", "en": "🇬🇧 English"}

T = {
    "uz": {
        "welcome": (
            "👋 Salom, <b>{name}</b>!\n\n"
            "Men <b>Instagram</b>, <b>YouTube</b> va <b>TikTok</b>dan video yuklab beraman 📥\n\n"
            "Shunchaki video <b>havolasini</b> yuboring — men videoni tashlayman.\n"
            "Video ostidagi <b>🎵 Qo'shiqni topish</b> tugmasi videodagi musiqani aniqlab beradi.\n"
            "🎶 Yoki <b>qo'shiq nomini</b> yozing — topib beraman.\n\n"
            "👥 Meni guruhga qo'shsangiz, u yerda ham havolalarni yuklab beraman."
        ),
        "help": (
            "❓ <b>Qanday foydalanish?</b>\n\n"
            "1️⃣ Instagram, YouTube yoki TikTok'da videoni oching → «Ulashish» → «Havolani nusxalash».\n"
            "2️⃣ Havolani shu yerga yuboring.\n"
            "3️⃣ Video keladi. Ostidagi tugmalar:\n"
            "   🎵 <b>Qo'shiqni topish</b> — videodagi musiqa nomi va ijrochisi\n"
            "   🎧 <b>MP3</b> — videoning ovozini audio qilib olish\n\n"
            "🎶 Qo'shiq nomini yozsangiz (masalan: <i>Shahzoda Bevafo</i>), topib, tinglash havolalari bilan yuboraman.\n\n"
            "ℹ️ Cheklovlar: video 50 MB gacha (Telegram cheklovi), YouTube'dan 20 daqiqagacha.\n"
            "Yopiq (private) akkauntlardagi videolarni yuklab bo'lmaydi."
        ),
        "btn_song": "🎵 Qo'shiqni topish",
        "btn_mp3": "🎧 MP3",
        "btn_help": "❓ Yordam",
        "btn_lang": "🌐 Til",
        "btn_youtube": "▶️ YouTube",
        "btn_spotify": "🟢 Spotify",
        "btn_apple": "🍎 Apple Music",
        "btn_shazam": "🔵 Shazam",
        "btn_check_sub": "✅ Obuna bo'ldim",
        "btn_join": "➕ Obuna bo'lish",
        "downloading": "⏳ Yuklanmoqda...",
        "uploading": "📤 Yuborilmoqda...",
        "busy": "⏳ Oldingi yuklash tugashini kuting.",
        "caption": "📥 @{bot} orqali yuklandi",
        "searching_song": "🎵 Qo'shiq qidirilmoqda...",
        "song_found": "🎵 <b>{title}</b>\n👤 {artist}{extra}\n\n📥 @{bot}",
        "song_not_found": "😕 Bu videoda qo'shiq topilmadi.\nMusiqa juda past yoki gap bilan aralash bo'lishi mumkin.",
        "making_mp3": "🎧 Audio tayyorlanmoqda...",
        "not_link": "🔗 Menga Instagram, YouTube yoki TikTok video <b>havolasini</b> yuboring.",
        "err_blocked": "🔒 Bu video yopiq yoki platforma vaqtincha yuklashni chekladi. Birozdan so'ng qayta urinib ko'ring.",
        "err_too_big": "📦 Video juda katta (50 MB dan ortiq). Uning o'rniga 🎧 MP3 ni olishingiz mumkin.",
        "err_too_long": "⏱ Video juda uzun (20 daqiqadan ortiq). 🎧 MP3 ni olishingiz mumkin.",
        "err_no_video": "🖼 Bu postda video topilmadi.",
        "err_unavailable": "❌ Video o'chirilgan yoki mavjud emas.",
        "err_live": "🔴 Jonli efirni yuklab bo'lmaydi.",
        "err_timeout": "⌛ Yuklash juda uzoq davom etdi. Qayta urinib ko'ring.",
        "err_failed": "😕 Yuklab bo'lmadi. Havolani tekshirib, qayta urinib ko'ring.",
        "choose_lang": "🌐 Tilni tanlang:",
        "lang_set": "✅ Til o'zgartirildi.",
        "slow_down": "⏳ Juda tez! Bir necha soniya kuting.",
        "banned": "⛔️ Siz bloklangansiz.",
        "must_subscribe": "📢 Botdan foydalanish uchun kanal(lar)ga obuna bo'ling va «✅ Obuna bo'ldim»ni bosing:",
        "sub_ok": "✅ Rahmat! Endi havolani yuboring.",
        "sub_not_yet": "❌ Hali obuna bo'lmagansiz.",
        "searching_music": "🔎 Qidirilmoqda...",
        "music_results": "🎶 <b>«{q}»</b> bo'yicha topildi. Tanlang:",
        "music_none": "😕 <b>«{q}»</b> bo'yicha qo'shiq topilmadi. Ijrochi va qo'shiq nomini boshqacha yozib ko'ring.",
        "query_short": "✍️ Qo'shiq yoki ijrochi nomini yozing (kamida 2 harf) yoki video havolasini yuboring.",
        "track_caption": "🎵 <b>{title}</b>\n👤 {artist}{album}\n\n🎧 30 soniyalik parcha. To'liq qo'shiqni quyidagi tugmalar orqali tinglang.\n📥 @{bot}",
        "btn_find_track": "🔎 Qo'shiqni tinglash",
        "btn_deezer": "🟣 Deezer",
        "btn_stats": "📊 Statistika",
        "err_platform_blocked": "⚠️ {platform} hozircha serverimizga yuklashga ruxsat bermayapti. Admin xabardor qilindi, tez orada tuzatiladi. Boshqa havola yoki qo'shiq nomini yuborib ko'ring.",
        "expired": "Bu tugma eskirgan. Havolani qayta yuboring.",
    },
    "ru": {
        "welcome": (
            "👋 Привет, <b>{name}</b>!\n\n"
            "Я скачиваю видео из <b>Instagram</b>, <b>YouTube</b> и <b>TikTok</b> 📥\n\n"
            "Просто отправь <b>ссылку</b> на видео — я пришлю его.\n"
            "Кнопка <b>🎵 Найти песню</b> под видео определит музыку из ролика.\n"
            "🎶 Или напиши <b>название песни</b> — я найду её.\n\n"
            "👥 Добавь меня в группу — буду скачивать ссылки и там."
        ),
        "help": (
            "❓ <b>Как пользоваться?</b>\n\n"
            "1️⃣ Открой видео в Instagram, YouTube или TikTok → «Поделиться» → «Копировать ссылку».\n"
            "2️⃣ Отправь ссылку сюда.\n"
            "3️⃣ Придёт видео. Кнопки под ним:\n"
            "   🎵 <b>Найти песню</b> — название и исполнитель музыки\n"
            "   🎧 <b>MP3</b> — звук из видео в виде аудио\n\n"
            "🎶 Напиши название песни — найду и пришлю со ссылками для прослушивания.\n\n"
            "ℹ️ Ограничения: видео до 50 МБ (лимит Telegram), с YouTube до 20 минут.\n"
            "Видео из закрытых аккаунтов скачать нельзя."
        ),
        "btn_song": "🎵 Найти песню",
        "btn_mp3": "🎧 MP3",
        "btn_help": "❓ Помощь",
        "btn_lang": "🌐 Язык",
        "btn_youtube": "▶️ YouTube",
        "btn_spotify": "🟢 Spotify",
        "btn_apple": "🍎 Apple Music",
        "btn_shazam": "🔵 Shazam",
        "btn_check_sub": "✅ Я подписался",
        "btn_join": "➕ Подписаться",
        "downloading": "⏳ Скачиваю...",
        "uploading": "📤 Отправляю...",
        "busy": "⏳ Дождись окончания предыдущей загрузки.",
        "caption": "📥 Скачано через @{bot}",
        "searching_song": "🎵 Ищу песню...",
        "song_found": "🎵 <b>{title}</b>\n👤 {artist}{extra}\n\n📥 @{bot}",
        "song_not_found": "😕 Песня в этом видео не найдена.\nВозможно, музыка слишком тихая или перекрыта речью.",
        "making_mp3": "🎧 Готовлю аудио...",
        "not_link": "🔗 Отправь мне <b>ссылку</b> на видео из Instagram, YouTube или TikTok.",
        "err_blocked": "🔒 Видео закрыто или платформа временно ограничила загрузку. Попробуй чуть позже.",
        "err_too_big": "📦 Видео слишком большое (больше 50 МБ). Можно взять 🎧 MP3.",
        "err_too_long": "⏱ Видео слишком длинное (больше 20 минут). Можно взять 🎧 MP3.",
        "err_no_video": "🖼 В этом посте нет видео.",
        "err_unavailable": "❌ Видео удалено или недоступно.",
        "err_live": "🔴 Прямой эфир скачать нельзя.",
        "err_timeout": "⌛ Загрузка заняла слишком много времени. Попробуй ещё раз.",
        "err_failed": "😕 Не удалось скачать. Проверь ссылку и попробуй ещё раз.",
        "choose_lang": "🌐 Выбери язык:",
        "lang_set": "✅ Язык изменён.",
        "slow_down": "⏳ Слишком быстро! Подожди пару секунд.",
        "banned": "⛔️ Ты заблокирован.",
        "must_subscribe": "📢 Чтобы пользоваться ботом, подпишись на канал(ы) и нажми «✅ Я подписался»:",
        "sub_ok": "✅ Спасибо! Теперь отправь ссылку.",
        "sub_not_yet": "❌ Ты ещё не подписался.",
        "searching_music": "🔎 Ищу...",
        "music_results": "🎶 Найдено по запросу <b>«{q}»</b>. Выбери:",
        "music_none": "😕 По запросу <b>«{q}»</b> ничего не найдено. Попробуй написать исполнителя и название иначе.",
        "query_short": "✍️ Напиши название песни или исполнителя (минимум 2 буквы) или отправь ссылку на видео.",
        "track_caption": "🎵 <b>{title}</b>\n👤 {artist}{album}\n\n🎧 Фрагмент 30 секунд. Полную песню слушай по кнопкам ниже.\n📥 @{bot}",
        "btn_find_track": "🔎 Послушать песню",
        "btn_deezer": "🟣 Deezer",
        "btn_stats": "📊 Статистика",
        "err_platform_blocked": "⚠️ {platform} сейчас не даёт скачивать с нашего сервера. Админ уведомлён, скоро исправим. Попробуй другую ссылку или название песни.",
        "expired": "Кнопка устарела. Отправь ссылку ещё раз.",
    },
    "en": {
        "welcome": (
            "👋 Hi, <b>{name}</b>!\n\n"
            "I download videos from <b>Instagram</b>, <b>YouTube</b> and <b>TikTok</b> 📥\n\n"
            "Just send a video <b>link</b> — I'll send the video back.\n"
            "The <b>🎵 Find song</b> button under the video identifies its music.\n"
            "🎶 Or type a <b>song name</b> — I'll find it.\n\n"
            "👥 Add me to a group and I'll download links there too."
        ),
        "help": (
            "❓ <b>How to use</b>\n\n"
            "1️⃣ Open a video on Instagram, YouTube or TikTok → «Share» → «Copy link».\n"
            "2️⃣ Send the link here.\n"
            "3️⃣ You get the video. Buttons under it:\n"
            "   🎵 <b>Find song</b> — the music's title and artist\n"
            "   🎧 <b>MP3</b> — the video's sound as audio\n\n"
            "🎶 Type a song name and I'll find it with links to listen.\n\n"
            "ℹ️ Limits: videos up to 50 MB (Telegram limit), YouTube up to 20 minutes.\n"
            "Videos from private accounts can't be downloaded."
        ),
        "btn_song": "🎵 Find song",
        "btn_mp3": "🎧 MP3",
        "btn_help": "❓ Help",
        "btn_lang": "🌐 Language",
        "btn_youtube": "▶️ YouTube",
        "btn_spotify": "🟢 Spotify",
        "btn_apple": "🍎 Apple Music",
        "btn_shazam": "🔵 Shazam",
        "btn_check_sub": "✅ I've joined",
        "btn_join": "➕ Join",
        "downloading": "⏳ Downloading...",
        "uploading": "📤 Sending...",
        "busy": "⏳ Wait for your previous download to finish.",
        "caption": "📥 Downloaded via @{bot}",
        "searching_song": "🎵 Looking for the song...",
        "song_found": "🎵 <b>{title}</b>\n👤 {artist}{extra}\n\n📥 @{bot}",
        "song_not_found": "😕 No song found in this video.\nThe music may be too quiet or mixed with speech.",
        "making_mp3": "🎧 Preparing audio...",
        "not_link": "🔗 Send me a video <b>link</b> from Instagram, YouTube or TikTok.",
        "err_blocked": "🔒 The video is private or the platform temporarily limited downloads. Try again later.",
        "err_too_big": "📦 The video is too large (over 50 MB). You can get 🎧 MP3 instead.",
        "err_too_long": "⏱ The video is too long (over 20 minutes). You can get 🎧 MP3 instead.",
        "err_no_video": "🖼 There's no video in this post.",
        "err_unavailable": "❌ The video was removed or is unavailable.",
        "err_live": "🔴 Live streams can't be downloaded.",
        "err_timeout": "⌛ The download took too long. Please try again.",
        "err_failed": "😕 Couldn't download it. Check the link and try again.",
        "choose_lang": "🌐 Choose a language:",
        "lang_set": "✅ Language changed.",
        "slow_down": "⏳ Too fast! Wait a few seconds.",
        "banned": "⛔️ You are banned.",
        "must_subscribe": "📢 To use the bot, join the channel(s) and tap «✅ I've joined»:",
        "sub_ok": "✅ Thanks! Now send a link.",
        "sub_not_yet": "❌ You haven't joined yet.",
        "searching_music": "🔎 Searching...",
        "music_results": "🎶 Results for <b>«{q}»</b>. Pick one:",
        "music_none": "😕 Nothing found for <b>«{q}»</b>. Try writing the artist and title differently.",
        "query_short": "✍️ Type a song or artist name (at least 2 letters) or send a video link.",
        "track_caption": "🎵 <b>{title}</b>\n👤 {artist}{album}\n\n🎧 30-second preview. Listen to the full song with the buttons below.\n📥 @{bot}",
        "btn_find_track": "🔎 Listen to the song",
        "btn_deezer": "🟣 Deezer",
        "btn_stats": "📊 Stats",
        "err_platform_blocked": "⚠️ {platform} isn't allowing downloads from our server right now. The admin has been notified. Try another link or a song name.",
        "expired": "This button has expired. Send the link again.",
    },
}


def t(lang: str, key: str, **kw) -> str:
    text = T.get(lang, T["uz"]).get(key) or T["uz"][key]
    return text.format(**kw) if kw and "{" in text else text


def all_variants(key: str) -> set[str]:
    return {T[lang][key] for lang in T}


def detect_lang(code: str | None) -> str:
    code = (code or "").lower()
    if code.startswith(("ru", "uk", "be", "kk")):
        return "ru"
    if code.startswith("en"):
        return "en"
    return "uz"
