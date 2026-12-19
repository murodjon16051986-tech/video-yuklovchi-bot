"""Links → video; 🎵 button → song recognition; 🎧 button → MP3."""
import json
import logging
import os
from html import escape

from aiogram import Bot, F, Router
from aiogram.enums import ChatAction
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, FSInputFile, Message
from sqlalchemy.ext.asyncio import AsyncSession

import db
from downloader import (
    DownloadError, Downloader, Link, Recognizer, cleanup, find_link, to_mp3,
)
from h_music import search_and_reply
from keyboards import media_kb, song_kb
from music import Music
from texts import t

log = logging.getLogger(__name__)
router = Router(name="download")

TG_DOWNLOAD_LIMIT = 20 * 1024 * 1024  # bots can download files up to 20 MB from Telegram
_active: set[int] = set()             # one job per user at a time


def _caption(lang: str, title: str, bot_username: str) -> str:
    title = escape(title.split("\n")[0][:150]) if title else ""
    tail = t(lang, "caption", bot=bot_username)
    return f"{title}\n\n{tail}" if title else tail


async def _safe_delete(msg: Message | None) -> None:
    if msg:
        try:
            await msg.delete()
        except TelegramBadRequest:
            pass


PLATFORM_NAMES = {"instagram": "Instagram", "youtube": "YouTube", "tiktok": "TikTok"}
_last_alert: dict[str, float] = {}


async def alert_admins(bot: Bot, config, platform: str, detail: str) -> None:
    """Tell admins (at most once an hour per platform) that a platform blocks the server."""
    import time
    now = time.monotonic()
    if now - _last_alert.get(platform, -1e9) < 3600:
        return
    _last_alert[platform] = now
    text = (f"⚠️ <b>{PLATFORM_NAMES.get(platform, platform)}</b> serverni blokladi.\n"
            f"<code>{escape(detail[:300])}</code>\n\n"
            f"Yechim: Render → Environment'ga yangi <code>{platform.upper()}_COOKIES</code> qo'shing yoki "
            f"Manual Deploy → Clear build cache & deploy (yt-dlp yangilanadi).")
    for admin_id in config.admin_ids:
        try:
            await bot.send_message(admin_id, text)
        except Exception:  # noqa: BLE001
            pass


@router.message(F.text | F.caption)
async def on_link(message: Message, user: db.User, session: AsyncSession, bot: Bot, bot_username: str,
                  dl: Downloader, music: Music, is_private: bool, config):
    link = find_link(message.text or message.caption)
    if link is None:
        text = message.text or ""
        if is_private and text and not text.startswith("/"):
            await search_and_reply(message, text, user, session, music, bot)  # treat it as a song name
        return
    if user.id in _active:
        if is_private:
            await message.reply(t(user.lang, "busy"))
        return

    media = await db.get_or_create_media(session, link.key, link.url, link.platform)
    await session.commit()  # don't hold a DB connection during the download

    # Already downloaded before → resend instantly by file_id
    if media.video_file_id:
        try:
            await message.reply_video(media.video_file_id, caption=_caption(user.lang, media.title, bot_username),
                                      reply_markup=media_kb(user.lang, media.id))
            await db.add_event(session, user.id, "video", link.platform, cached=True)
            return
        except TelegramBadRequest:
            media.video_file_id = None  # file_id no longer valid → download again

    _active.add(user.id)
    status = await message.reply(t(user.lang, "downloading"))
    video = None
    try:
        await bot.send_chat_action(message.chat.id, ChatAction.UPLOAD_VIDEO)
        video = await dl.video(link)
        try:
            await status.edit_text(t(user.lang, "uploading"))
        except TelegramBadRequest:
            pass
        sent = await message.reply_video(
            FSInputFile(video.path), caption=_caption(user.lang, video.title, bot_username),
            duration=video.duration or None, width=video.width or None, height=video.height or None,
            thumbnail=FSInputFile(video.thumb) if video.thumb else None, supports_streaming=True,
            reply_markup=media_kb(user.lang, media.id), request_timeout=300,
        )
        file = sent.video or sent.document or sent.animation
        media.video_file_id = file.file_id if file else None
        media.title = video.title
        await db.add_event(session, user.id, "video", link.platform)
        await _safe_delete(status)
    except DownloadError as e:
        await db.add_event(session, user.id, "error", link.platform)
        offer_mp3 = e.code in ("too_big", "too_long")
        if e.code == "platform_blocked":
            await alert_admins(bot, config, link.platform, str(e))
        try:
            await status.edit_text(t(user.lang, f"err_{e.code}", platform=PLATFORM_NAMES.get(link.platform, "")),
                                   reply_markup=media_kb(user.lang, media.id, with_song=False) if offer_mp3 else None)
        except TelegramBadRequest:
            pass
    except TelegramBadRequest as e:
        log.warning("Upload failed for %s: %s", link.url, e)
        await db.add_event(session, user.id, "error", link.platform)
        await status.edit_text(t(user.lang, "err_too_big"),
                               reply_markup=media_kb(user.lang, media.id, with_song=False))
    finally:
        _active.discard(user.id)
        cleanup(video.path if video else None)


async def _source_file(bot: Bot, dl: Downloader, media: db.Media, message: Message | None) -> str:
    """A local media file with the sound of this link: from Telegram if small enough, else from the site."""
    video = message.video if message else None
    if media.video_file_id and video and (video.file_size or 0) <= TG_DOWNLOAD_LIMIT:
        path = os.path.join(dl.workdir(), "video.mp4")
        try:
            await bot.download(media.video_file_id, destination=path)
            return path
        except TelegramBadRequest:
            cleanup(path)
    path, _, _ = await dl.audio(Link(url=media.url, platform=media.platform, key=media.key))
    return path


async def _load_media(call: CallbackQuery, session: AsyncSession, lang: str) -> db.Media | None:
    try:
        media = await session.get(db.Media, int(call.data.split(":")[1]))
    except (IndexError, ValueError):
        media = None
    if media is None:
        await call.answer(t(lang, "expired"), show_alert=True)
    return media


@router.callback_query(F.data.startswith("song:"))
async def find_song(call: CallbackQuery, user: db.User, session: AsyncSession, bot: Bot, bot_username: str,
                    dl: Downloader, rec: Recognizer):
    media = await _load_media(call, session, user.lang)
    if media is None:
        return
    song = db.song_of(media)
    status = None
    if song is None:  # not searched yet
        if user.id in _active:
            await call.answer(t(user.lang, "busy"), show_alert=True)
            return
        await call.answer(t(user.lang, "searching_song"))
        status = await call.message.reply(t(user.lang, "searching_song"))
        _active.add(user.id)
        await session.commit()
        path = None
        try:
            path = await _source_file(bot, dl, media, call.message)
            song = await rec.recognize(path) or {}
        except DownloadError as e:
            await db.add_event(session, user.id, "error", media.platform)
            await status.edit_text(t(user.lang, f"err_{e.code}", platform=PLATFORM_NAMES.get(media.platform, "")))
            return
        finally:
            _active.discard(user.id)
            cleanup(path)
        media.song_json = json.dumps(song, ensure_ascii=False)
    else:
        await call.answer()

    await _safe_delete(status)
    if not song:
        await db.add_event(session, user.id, "song_miss", media.platform)
        await call.message.reply(t(user.lang, "song_not_found"),
                                 reply_markup=media_kb(user.lang, media.id, with_song=False))
        return
    await db.add_event(session, user.id, "song", media.platform)
    extra = ""
    if song.get("album"):
        extra += f"\n💿 {escape(song['album'])}"
    if song.get("year"):
        extra += f" ({escape(str(song['year']))})"
    if song.get("genre"):
        extra += f"\n🎼 {escape(song['genre'])}"
    text = t(user.lang, "song_found", title=escape(song["title"]), artist=escape(song["artist"]),
             extra=extra, bot=bot_username)
    kb = song_kb(user.lang, song, media.id)
    if song.get("cover"):
        try:
            await call.message.reply_photo(song["cover"], caption=text, reply_markup=kb)
            return
        except TelegramBadRequest:
            pass
    await call.message.reply(text, reply_markup=kb, disable_web_page_preview=True)


@router.callback_query(F.data.startswith("mp3:"))
async def get_mp3(call: CallbackQuery, user: db.User, session: AsyncSession, bot: Bot, bot_username: str,
                  dl: Downloader):
    media = await _load_media(call, session, user.lang)
    if media is None:
        return
    song = db.song_of(media) or {}
    caption = t(user.lang, "caption", bot=bot_username)
    if media.audio_file_id:
        await call.answer()
        await call.message.reply_audio(media.audio_file_id, caption=caption)
        await db.add_event(session, user.id, "audio", media.platform, cached=True)
        return
    if user.id in _active:
        await call.answer(t(user.lang, "busy"), show_alert=True)
        return
    await call.answer(t(user.lang, "making_mp3"))
    status = await call.message.reply(t(user.lang, "making_mp3"))
    _active.add(user.id)
    await session.commit()
    src = mp3 = None
    try:
        await bot.send_chat_action(call.message.chat.id, ChatAction.UPLOAD_VOICE)
        title = song.get("title") or (media.title.split("\n")[0][:80] if media.title else "audio")
        artist = song.get("artist") or ""
        src = await _source_file(bot, dl, media, call.message)
        if src.endswith(".mp3") and not artist:
            mp3 = src
        else:
            mp3 = os.path.join(os.path.dirname(src), "audio.mp3")
            if not await to_mp3(src, mp3, title, artist):
                raise DownloadError("failed")
        safe = "".join(c for c in f"{artist} - {title}" if c not in '\\/:*?"<>|').strip(" -")[:60] or "audio"
        sent = await call.message.reply_audio(FSInputFile(mp3, filename=f"{safe}.mp3"), title=title,
                                              performer=artist or None, caption=caption, request_timeout=300)
        media.audio_file_id = sent.audio.file_id if sent.audio else None
        await db.add_event(session, user.id, "audio", media.platform)
        await _safe_delete(status)
    except DownloadError as e:
        await db.add_event(session, user.id, "error", media.platform)
        await status.edit_text(t(user.lang, f"err_{e.code}", platform=PLATFORM_NAMES.get(media.platform, "")))
    finally:
        _active.discard(user.id)
        cleanup(src)
        if mp3 and mp3 != src:
            cleanup(mp3)
