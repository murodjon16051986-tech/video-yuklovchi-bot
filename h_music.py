"""Song search by name → list → 30-second preview with cover and listen links."""
import logging
from html import escape

from aiogram import Bot, F, Router
from aiogram.enums import ChatAction
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import BufferedInputFile, CallbackQuery, Message, URLInputFile
from sqlalchemy.ext.asyncio import AsyncSession

import db
from keyboards import results_kb, track_kb
from music import Music
from texts import t

log = logging.getLogger(__name__)
router = Router(name="music")


async def search_and_reply(target: Message, query: str, user: db.User, session: AsyncSession, music: Music,
                           bot: Bot) -> None:
    query = " ".join(query.split())
    if len(query) < 2:
        await target.answer(t(user.lang, "query_short"))
        return
    await bot.send_chat_action(target.chat.id, ChatAction.TYPING)
    tracks = await music.search(query)
    await db.add_event(session, user.id, "search", "music")
    if not tracks:
        await target.answer(t(user.lang, "music_none", q=escape(query[:60])))
        return
    await target.answer(t(user.lang, "music_results", q=escape(query[:60])), reply_markup=results_kb(tracks))


@router.callback_query(F.data.startswith("trk:"))
async def send_track(call: CallbackQuery, user: db.User, session: AsyncSession, bot: Bot, bot_username: str,
                     music: Music):
    track = await music.track(call.data.split(":", 1)[1])
    if not track:
        await call.answer(t(user.lang, "expired"), show_alert=True)
        return
    await call.answer(f"🎵 {track['artist']} — {track['title']}"[:190])
    await bot.send_chat_action(call.message.chat.id, ChatAction.UPLOAD_VOICE)
    album = f"\n💿 {escape(track['album'])}" if track.get("album") else ""
    caption = t(user.lang, "track_caption", title=escape(track["title"]), artist=escape(track["artist"]),
                album=album, bot=bot_username)
    kb = track_kb(user.lang, track)
    audio = await music.download(track["preview"])
    if audio:
        safe = "".join(c for c in f"{track['artist']} - {track['title']}" if c not in '\\/:*?"<>|')[:60]
        try:
            await call.message.answer_audio(
                BufferedInputFile(audio, filename=f"{safe}.mp3"), title=track["title"], performer=track["artist"],
                duration=30, caption=caption, reply_markup=kb,
                thumbnail=URLInputFile(track["cover"]) if track.get("cover") else None)
            await db.add_event(session, user.id, "track", track.get("source", ""))
            return
        except TelegramBadRequest as e:
            log.warning("send preview failed: %s", e)
    # no preview available → cover + links
    if track.get("cover"):
        try:
            await call.message.answer_photo(track["cover"], caption=caption, reply_markup=kb)
            await db.add_event(session, user.id, "track", track.get("source", ""))
            return
        except TelegramBadRequest:
            pass
    await call.message.answer(caption, reply_markup=kb)
    await db.add_event(session, user.id, "track", track.get("source", ""))


@router.callback_query(F.data.startswith("sq:"))
async def search_recognized(call: CallbackQuery, user: db.User, session: AsyncSession, bot: Bot, music: Music):
    """From a Shazam result: search the recognized song so it can be played."""
    try:
        media = await session.get(db.Media, int(call.data.split(":")[1]))
    except (IndexError, ValueError):
        media = None
    song = db.song_of(media) if media else None
    if not song:
        await call.answer(t(user.lang, "expired"), show_alert=True)
        return
    await call.answer(t(user.lang, "searching_music"))
    await search_and_reply(call.message, f"{song['artist']} {song['title']}", user, session, music, bot)
