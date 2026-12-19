"""Offline end-to-end test. Real yt-dlp (from a local HTTP server), real ffmpeg, fake Telegram, fake Shazam.
Run: python test_flow.py
"""
import asyncio
import functools
import http.server
import os
import subprocess
import sys
import threading
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///test.db")
os.environ.update(BOT_TOKEN="123456:TEST", ADMIN_IDS="1", THROTTLE_RATE="1000", USE_POLLING=os.environ.get("USE_POLLING", "1"))
if os.path.exists("test.db"):
    os.remove("test.db")

from aiogram.client.session.base import BaseSession  # noqa: E402
from aiogram.methods import (  # noqa: E402
    AnswerCallbackQuery, DeleteMessage, EditMessageText, GetFile, GetMe, SendAudio, SendMessage, SendPhoto,
    SendVideo,
)
from aiogram.types import Audio, Chat, File, Message as TgMessage, Update, User as TgUser, Video  # noqa: E402

import downloader  # noqa: E402
import main  # noqa: E402

BOT_ID = 999
MEDIA_DIR = "/tmp/vbot_media"


def make_test_video():
    os.makedirs(MEDIA_DIR, exist_ok=True)
    path = os.path.join(MEDIA_DIR, "clip.mp4")
    if not os.path.exists(path):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=25",
                        "-f", "lavfi", "-i", "sine=frequency=440", "-t", "40", "-c:v", "libx264", "-pix_fmt",
                        "yuv420p", "-c:a", "aac", "-shortest", path], check=True)
    return path


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=MEDIA_DIR)
    handler.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.calls, self.next_id, self.uploaded = [], 1000, []

    async def close(self):
        pass

    async def stream_content(self, url, *a, **k):  # bot.download → the test video
        with open(os.path.join(MEDIA_DIR, "clip.mp4"), "rb") as f:
            yield f.read()

    def _msg(self, chat_id, **extra):
        self.next_id += 1
        return TgMessage(message_id=self.next_id, date=datetime.now(), chat=Chat(id=chat_id, type="private"),
                         from_user=TgUser(id=BOT_ID, is_bot=True, first_name="Bot"), **extra)

    async def make_request(self, bot, method, timeout=None):
        res = await self._make(bot, method)
        return res.as_(bot) if isinstance(res, TgMessage) else res

    async def _make(self, bot, method):
        self.calls.append(method)
        if isinstance(method, GetMe):
            return TgUser(id=BOT_ID, is_bot=True, first_name="Bot", username="TestDlBot")
        if isinstance(method, SendVideo):
            if not isinstance(method.video, str):
                self.uploaded.append(os.path.getsize(method.video.path))
            return self._msg(method.chat_id, video=Video(file_id="VID123", file_unique_id="u", width=640,
                                                         height=360, duration=40, file_size=500_000))
        if isinstance(method, SendAudio):
            if hasattr(method.audio, "path"):
                self.uploaded.append(os.path.getsize(method.audio.path))
            return self._msg(method.chat_id, audio=Audio(file_id="AUD123", file_unique_id="a", duration=40))
        if isinstance(method, (SendMessage, SendPhoto)):
            return self._msg(method.chat_id, text=getattr(method, "text", None) or "x")
        if isinstance(method, EditMessageText):
            return True
        if isinstance(method, GetFile):
            return File(file_id=method.file_id, file_unique_id="u", file_path="videos/x.mp4")
        return True

    def to(self, chat_id, *types):
        return [c for c in self.calls if isinstance(c, types) and getattr(c, "chat_id", None) == chat_id]


counter = iter(range(1, 10**6))


def msg(uid, text, chat_id=None, chat_type="private"):
    data = {"message_id": next(counter) + 5000, "date": int(datetime.now().timestamp()),
            "chat": {"id": chat_id or uid, "type": chat_type, "title": "G" if chat_type != "private" else None},
            "from": {"id": uid, "is_bot": False, "first_name": "U", "language_code": "uz"}, "text": text}
    if text.startswith("/"):
        data["entities"] = [{"type": "bot_command", "offset": 0, "length": len(text.split()[0])}]
    return Update(update_id=next(counter), message=data)


def cb(uid, data, with_video=True):
    m = {"message_id": 77, "date": int(datetime.now().timestamp()), "chat": {"id": uid, "type": "private"},
         "from": {"id": BOT_ID, "is_bot": True, "first_name": "Bot"}}
    if with_video:
        m["video"] = {"file_id": "VID123", "file_unique_id": "u", "width": 640, "height": 360, "duration": 40,
                      "file_size": 500_000}
    return Update(update_id=next(counter), callback_query={
        "id": str(next(counter)), "chat_instance": "c", "data": data,
        "from": {"id": uid, "is_bot": False, "first_name": "U"}, "message": m})


def unit_tests():
    f = downloader.find_link
    cases = {
        "qara https://www.instagram.com/reel/DAbc_12-x/?igsh=xyz": ("instagram", "ig:DAbc_12-x"),
        "https://instagram.com/p/C1/": ("instagram", "ig:C1"),
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=10": ("youtube", "yt:dQw4w9WgXcQ"),
        "https://youtu.be/dQw4w9WgXcQ?si=1": ("youtube", "yt:dQw4w9WgXcQ"),
        "https://youtube.com/shorts/abcDEF12345?feature=share": ("youtube", "yt:abcDEF12345"),
        "https://m.youtube.com/watch?v=dQw4w9WgXcQ": ("youtube", "yt:dQw4w9WgXcQ"),
        "https://vm.tiktok.com/ZMabc/": ("tiktok", None),
        "https://www.tiktok.com/@u/video/123": ("tiktok", None),
    }
    for text, (plat, key) in cases.items():
        link = f(text)
        assert link and link.platform == plat, (text, link)
        if key:
            assert link.key == key, (text, link.key)
    assert f("salom") is None and f("https://google.com") is None
    print("✓ link detection & cache keys")
    track = {"title": "Song", "subtitle": "Artist", "images": {"coverart": "http://c.jpg"},
             "share": {"href": "https://shazam.com/t"},
             "sections": [{"metadata": [{"title": "Album", "text": "Al"}, {"title": "Released", "text": "2020"}]}],
             "genres": {"primary": "Pop"},
             "hub": {"options": [{"actions": [{"uri": "https://music.apple.com/x"}]}]}}
    p = downloader.parse_track(track)
    assert p["title"] == "Song" and p["album"] == "Al" and p["apple"].startswith("https://music.apple")
    print("✓ Shazam response parsing")


async def run():
    unit_tests()
    make_test_video()
    serve()

    # Real yt-dlp + ffmpeg path, on the local file (generic extractor)
    dl = downloader.Downloader(2)
    link = downloader.Link(url="http://127.0.0.1:8765/clip.mp4", platform="youtube", key="t")
    v = await dl.video(link)
    assert os.path.getsize(v.path) > 10_000 and v.path.endswith(".mp4"), v
    downloader.cleanup(v.path)
    a, _, _ = await dl.audio(link)
    assert a.endswith(".mp3") and os.path.getsize(a) > 10_000
    assert 39 < await downloader.duration_of(a) < 41
    downloader.cleanup(a)
    print("✓ real yt-dlp download → mp4 and → mp3")
    try:
        await dl.video(downloader.Link(url="http://127.0.0.1:8765/missing.mp4", platform="youtube", key="m"))
        raise AssertionError("should fail")
    except downloader.DownloadError as e:
        assert e.code in ("unavailable", "failed"), e.code
    print("✓ errors are classified")

    # Real recognizer pipeline up to the network call (Shazam is mocked)
    rec = downloader.Recognizer()
    seen = []

    async def fake_recognize(path):
        seen.append(await downloader.duration_of(path))
        return {"track": {"title": "Test Song", "subtitle": "Test Artist", "images": {"coverart": "http://x/c.jpg"},
                          "share": {"href": "https://www.shazam.com/track/1"}}} if len(seen) >= 2 else {}
    rec.shazam.recognize = fake_recognize
    song = await rec.recognize(os.path.join(MEDIA_DIR, "clip.mp4"))
    assert song and song["artist"] == "Test Artist" and len(seen) == 2 and 14 < seen[0] < 16, (song, seen)
    print("✓ recognizer cuts 15s pieces and retries other parts")

    # ---------------- full bot flow
    bot, dp, database = main.build()
    fake = FakeSession()
    bot.session = fake
    dp["rec"].shazam.recognize = fake_recognize
    real_video = dp["dl"].video
    calls = {"video": 0}

    async def video_via_local(link):  # pretend instagram link points to our local file
        calls["video"] += 1
        return await real_video(downloader.Link(url="http://127.0.0.1:8765/clip.mp4", platform=link.platform,
                                                key=link.key))
    dp["dl"].video = video_via_local
    await dp.emit_startup(bot=bot)
    feed = lambda u: dp.feed_update(bot, u)  # noqa: E731
    U, ADMIN, U2 = 100, 1, 200

    await feed(msg(U, "/start"))
    assert "Instagram" in fake.to(U, SendMessage)[0].text
    print("✓ /start")

    fake.calls.clear()
    await feed(msg(U, "https://www.instagram.com/reel/ABC123/?igsh=1"))
    vids = fake.to(U, SendVideo)
    assert len(vids) == 1 and fake.uploaded and fake.uploaded[0] > 10_000
    kb = vids[0].reply_markup.inline_keyboard[0]
    assert kb[0].callback_data.startswith("song:") and kb[1].callback_data.startswith("mp3:")
    assert "@TestDlBot" in vids[0].caption
    assert any(isinstance(c, DeleteMessage) for c in fake.calls), "status message removed"
    print("✓ link → video with 🎵 and 🎧 buttons")

    fake.calls.clear()
    await feed(msg(U2, "manga https://instagram.com/reel/ABC123 ni tashla"))
    v2 = fake.to(U2, SendVideo)
    assert v2 and v2[0].video == "VID123" and calls["video"] == 1
    print("✓ same video again → instant from cache (no re-download)")

    media_id = kb[0].callback_data.split(":")[1]
    fake.calls.clear()
    seen.clear()
    await feed(cb(U, f"song:{media_id}"))
    photos = fake.to(U, SendPhoto)
    assert photos and "Test Song" in photos[0].caption and "Test Artist" in photos[0].caption, fake.calls
    urls = [b.url for row in photos[0].reply_markup.inline_keyboard for b in row if b.url]
    assert any("youtube.com/results" in u for u in urls) and any("spotify" in u for u in urls)
    print("✓ 🎵 → song title, artist, cover, YouTube/Spotify/Shazam buttons")

    fake.calls.clear()
    n = len(seen)
    await feed(cb(U2, f"song:{media_id}"))
    assert fake.to(U2, SendPhoto) and len(seen) == n
    print("✓ song result cached for everyone")

    fake.calls.clear()
    await feed(cb(U, f"mp3:{media_id}"))
    auds = fake.to(U, SendAudio)
    assert auds and auds[0].title == "Test Song" and auds[0].performer == "Test Artist"
    assert "Test Artist - Test Song.mp3" == auds[0].audio.filename
    fake.calls.clear()
    await feed(cb(U2, f"mp3:{media_id}"))
    assert fake.to(U2, SendAudio)[0].audio == "AUD123"
    print("✓ 🎧 → MP3 named after the song, then cached")

    # errors
    async def private_video(link):
        raise downloader.DownloadError("blocked")
    dp["dl"].video = private_video
    fake.calls.clear()
    await feed(msg(U, "https://www.instagram.com/p/PRIVATE1/"))
    edits = [c for c in fake.calls if isinstance(c, EditMessageText)]
    assert edits and "🔒" in edits[-1].text
    print("✓ private/blocked video → clear message")

    # platform blocks the server → friendly message + one admin alert per hour
    async def bot_check(link):
        raise downloader.Downloader._classify(Exception(
            "ERROR: [youtube] x: Sign in to confirm you’re not a bot. Use --cookies"))
    dp["dl"].video = bot_check
    fake.calls.clear()
    await feed(msg(U, "https://youtube.com/shorts/aaaaaaaaaaa"))
    await feed(msg(U, "https://youtube.com/shorts/bbbbbbbbbbb"))
    edits = [c for c in fake.calls if isinstance(c, EditMessageText)]
    assert "YouTube hozircha" in edits[-1].text, edits[-1].text
    alerts = [c for c in fake.to(ADMIN, SendMessage) if "serverni blokladi" in c.text]
    assert len(alerts) == 1 and "YOUTUBE_COOKIES" in alerts[0].text
    print("✓ YouTube bot-check → clear message, admin alerted once")

    # song search by name
    music = dp["music"]
    tracks = [{"id": "dz1", "title": "Bevafo", "artist": "Shahzoda", "duration": 201, "preview": "http://p/1.mp3",
               "cover": "http://c/1.jpg", "album": "Best", "link": "https://www.deezer.com/track/1", "source": "deezer"},
              {"id": "dz2", "title": "Yor-yor", "artist": "Shahzoda", "duration": 180, "preview": "http://p/2.mp3",
               "cover": "", "album": "", "link": "", "source": "deezer"}]
    queries = []

    async def fake_search(q, limit=8):
        queries.append(q)
        return [] if "qwerty" in q else tracks

    async def fake_track(tid):
        return next((x for x in tracks if x["id"] == tid), None)

    async def fake_dl(url, limit=0):
        return b"ID3" + b"\0" * 5000
    music.search, music.track, music.download = fake_search, fake_track, fake_dl

    fake.calls.clear()
    await feed(msg(U, "shahzoda bevafo"))
    res = fake.to(U, SendMessage)[-1]
    labels = [r[0].text for r in res.reply_markup.inline_keyboard]
    assert "1. Shahzoda — Bevafo · 3:21" == labels[0] and len(labels) == 2, labels
    await feed(cb(U, "trk:dz1", with_video=False))
    au = fake.to(U, SendAudio)[-1]
    assert au.title == "Bevafo" and au.performer == "Shahzoda" and "30" in au.caption
    urls = [b.url for row in au.reply_markup.inline_keyboard for b in row]
    assert any("deezer.com" in u for u in urls) and any("spotify" in u for u in urls)
    print("✓ song name → list → 30s preview with Deezer/Spotify/YouTube links")

    fake.calls.clear()
    await feed(msg(U, "qwertyqwerty"))
    assert "topilmadi" in fake.to(U, SendMessage)[-1].text
    await feed(msg(U, "a"))
    assert "kamida 2" in fake.to(U, SendMessage)[-1].text
    await feed(msg(U, "hello", chat_id=-100, chat_type="supergroup"))
    assert not fake.to(-100, SendMessage)
    print("✓ no results / too short / silence in groups")

    fake.calls.clear()
    await feed(cb(U, f"sq:{media_id}", with_video=False))
    assert queries[-1] == "Test Artist Test Song" and fake.to(U, SendMessage)
    print("✓ Shazam result → '🔎 Qo'shiqni tinglash' searches the recognized song")

    dp["dl"].video = video_via_local
    fake.calls.clear()
    await feed(msg(U, "https://youtu.be/dQw4w9WgXcQ", chat_id=-100, chat_type="supergroup"))
    assert fake.to(-100, SendVideo)
    print("✓ works in groups")

    # admin-only stats
    fake.calls.clear()
    await feed(msg(ADMIN, "/start"))
    kb_admin = [b.text for row in fake.to(ADMIN, SendMessage)[-1].reply_markup.keyboard for b in row]
    await feed(msg(U, "/start"))
    kb_user = [b.text for row in fake.to(U, SendMessage)[-1].reply_markup.keyboard for b in row]
    assert "📊 Statistika" in kb_admin and "📊 Statistika" not in kb_user
    await feed(msg(ADMIN, "📊 Statistika"))
    assert "Bot statistikasi" in fake.to(ADMIN, SendMessage)[-1].text
    print("✓ '📊 Statistika' button only on the admin's keyboard")

    fake.calls.clear()
    await feed(msg(U, "/stats"))
    assert not any("statistikasi" in (c.text or "") for c in fake.to(U, SendMessage))
    await feed(msg(ADMIN, "/stats"))
    st = fake.to(ADMIN, SendMessage)[-1].text
    assert "Jami: <b>3</b>" in st and "Videolar: <b>3</b>" in st and "Guruhlar: <b>1</b>" in st, st
    assert "Nom bo'yicha qidiruv:</b> 3" in st and "Yuborilgan qo'shiqlar:</b> 1" in st, st
    print("✓ stats visible only to admin:\n" + "\n".join("     " + l for l in st.split("\n")))

    await feed(msg(ADMIN, "/ban 200"))
    fake.calls.clear()
    await feed(msg(U2, "https://youtu.be/dQw4w9WgXcQ"))
    assert "⛔️" in fake.to(U2, SendMessage)[0].text
    print("✓ ban")

    import middlewares
    th = middlewares.ThrottleMiddleware(rate=6)
    answered = []

    class Ev:
        async def answer(self, text):
            answered.append(text)

    async def h(e, d):
        return "ok"
    from types import SimpleNamespace
    data = {"user": SimpleNamespace(id=5, lang="uz"), "is_admin": False, "is_private": True}
    res = [await th(h, Ev(), data) for _ in range(10)]
    assert res.count("ok") == 6 and len(answered) == 1
    print("✓ anti-flood (6 messages / 10 s)")

    await dp.emit_shutdown(bot=bot)
    print("\nALL TESTS PASSED")


if __name__ == "__main__":
    asyncio.run(run())
