"""Admin only: statistics, broadcast, ban. Regular users never see these."""
import asyncio
import logging
from html import escape

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter
from aiogram.filters import Command, CommandObject, MagicData
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

import db
from keyboards import admin_kb
from texts import all_variants

log = logging.getLogger(__name__)
router = Router(name="admin")
router.message.filter(MagicData(F.is_admin & F.is_private))
router.callback_query.filter(MagicData(F.is_admin))

_state = {"broadcast": False}
_tasks: set = set()

PLATFORM_ICONS = {"instagram": "📸 Instagram", "youtube": "▶️ YouTube", "tiktok": "🎵 TikTok"}


async def stats_text(session: AsyncSession) -> str:
    s = await db.stats(session)
    plat = "\n".join(
        f"   {PLATFORM_ICONS.get(p, p)}: <b>{n}</b> (24 soat: {s['by_platform_1d'].get(p, 0)})"
        for p, n in sorted(s["by_platform"].items(), key=lambda x: -x[1])) or "   —"
    songs_total = s["songs"] + s["song_miss"]
    rate = f" ({round(100 * s['songs'] / songs_total)}% topildi)" if songs_total else ""
    return (
        "📊 <b>Bot statistikasi</b>\n\n"
        "👥 <b>Foydalanuvchilar</b>\n"
        f"   Jami: <b>{s['users']}</b>\n"
        f"   Bugun foydalanganlar (24 soat): <b>{s['using_1d']}</b>\n"
        f"   Faol: 24 soat <b>{s['active_1d']}</b> · 7 kun <b>{s['active_7d']}</b> · 30 kun <b>{s['active_30d']}</b>\n"
        f"   Yangi: 24 soat <b>{s['new_1d']}</b> · 7 kun <b>{s['new_7d']}</b>\n"
        f"   Botni to'xtatganlar: <b>{s['blocked']}</b>\n"
        f"   Guruhlar: <b>{s['groups']}</b>\n\n"
        "📥 <b>Yuklashlar</b>\n"
        f"   Videolar: <b>{s['videos']}</b> (24 soat: <b>{s['videos_1d']}</b>)\n"
        f"{plat}\n"
        f"   MP3: <b>{s['audios']}</b>\n"
        f"   Keshdan bir zumda: <b>{s['cached']}</b>\n\n"
        f"🎵 <b>Videodan qo'shiq aniqlash:</b> {songs_total}{rate}\n"
        f"🔎 <b>Nom bo'yicha qidiruv:</b> {s['searches']} (24 soat: {s['searches_1d']})\n"
        f"🎧 <b>Yuborilgan qo'shiqlar:</b> {s['tracks']}\n"
        f"⚠️ Xatolar (24 soat): <b>{s['errors_1d']}</b>"
    )


HELP = (
    "🛠 <b>Admin panel</b> (faqat sizga ko'rinadi)\n\n"
    "/stats — statistika\n"
    "/broadcast — xabarga reply qilib yozing: hammaga yuboriladi\n"
    "/ban ID · /unban ID — bloklash"
)


@router.message(Command("admin"))
async def admin(message: Message):
    await message.answer(HELP, reply_markup=admin_kb())


@router.message(Command("stats"))
@router.message(F.text.in_(all_variants("btn_stats")))
async def stats_cmd(message: Message, session: AsyncSession):
    await message.answer(await stats_text(session))


@router.callback_query(F.data == "adm:stats")
async def stats_cb(call: CallbackQuery, session: AsyncSession):
    await call.answer()
    text = await stats_text(session)
    try:
        await call.message.edit_text(text, reply_markup=admin_kb())
    except TelegramBadRequest:
        await call.message.answer(text, reply_markup=admin_kb())


@router.callback_query(F.data == "adm:bc_help")
async def bc_help(call: CallbackQuery):
    await call.answer()
    await call.message.answer(
        "📣 Istalgan postni (matn, rasm, video, tugmalari bilan) botga yuboring, "
        "so'ng unga <b>reply</b> qilib /broadcast yozing.")


@router.message(Command("ban", "unban"))
async def ban(message: Message, command: CommandObject, session: AsyncSession):
    arg = (command.args or "").strip()
    if not arg.isdigit():
        await message.answer(f"Foydalanish: /{command.command} 123456789")
        return
    u = await session.get(db.User, int(arg))
    if not u:
        await message.answer("Foydalanuvchi topilmadi.")
        return
    u.is_banned = command.command == "ban"
    await message.answer(("⛔️ Bloklandi" if u.is_banned else "✅ Blokdan chiqarildi") + f": <code>{u.id}</code>")


async def _run_broadcast(bot: Bot, database: db.Database, admin_chat: int, src_id: int):
    ok = fail = 0
    try:
        async with database.sessionmaker() as s:
            targets = await db.broadcast_targets(s)
        dead = []
        for i, uid in enumerate(targets, 1):
            for _ in range(3):
                try:
                    await bot.copy_message(uid, admin_chat, src_id)
                    ok += 1
                    break
                except TelegramRetryAfter as e:
                    await asyncio.sleep(e.retry_after + 1)
                except TelegramForbiddenError:
                    dead.append(uid)
                    fail += 1
                    break
                except TelegramBadRequest:
                    fail += 1
                    break
            await asyncio.sleep(0.04)
            if i % 1000 == 0:
                await bot.send_message(admin_chat, f"⏳ {i}/{len(targets)}…")
        async with database.sessionmaker() as s:
            for uid in dead:
                await db.mark_blocked_bot(s, uid)
            await s.commit()
        await bot.send_message(admin_chat, f"✅ Tarqatish tugadi.\nYetkazildi: <b>{ok}</b>\nXato: <b>{fail}</b>")
    except Exception as e:  # noqa: BLE001
        log.exception("Broadcast crashed")
        await bot.send_message(admin_chat, f"❌ Xato: {escape(str(e))}")
    finally:
        _state["broadcast"] = False


@router.message(Command("broadcast"))
async def broadcast(message: Message, bot: Bot, database: db.Database):
    if not message.reply_to_message:
        await message.answer("Postga <b>reply</b> qilib /broadcast yozing.")
        return
    if _state["broadcast"]:
        await message.answer("⏳ Oldingi tarqatish hali tugamadi.")
        return
    _state["broadcast"] = True
    await message.answer("🚀 Tarqatish boshlandi.")
    task = asyncio.create_task(_run_broadcast(bot, database, message.chat.id, message.reply_to_message.message_id))
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)
