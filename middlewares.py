import logging
import time
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware, Bot
from aiogram.enums import ChatMemberStatus, ChatType
from aiogram.types import CallbackQuery, Message, TelegramObject

import db
from config import Config
from keyboards import subscribe_kb
from texts import detect_lang, t

log = logging.getLogger(__name__)


class DbMiddleware(BaseMiddleware):
    def __init__(self, database: db.Database, config: Config):
        self.database = database
        self.config = config

    async def __call__(self, handler: Callable[[TelegramObject, dict], Awaitable[Any]],
                       event: TelegramObject, data: dict) -> Any:
        tg_user = data.get("event_from_user")
        chat = data.get("event_chat")
        if tg_user is None or tg_user.is_bot:
            return None
        is_private = chat is None or chat.type == ChatType.PRIVATE
        async with self.database.sessionmaker() as session:
            user, created = await db.get_or_create_user(session, tg_user, detect_lang(tg_user.language_code))
            if not is_private and chat is not None:
                await db.touch_chat(session, chat.id, chat.title or "")
            await session.commit()
            data.update(session=session, user=user, is_new=created, config=self.config, is_private=is_private,
                        is_admin=tg_user.id in self.config.admin_ids)
            if user.is_banned and not data["is_admin"]:
                if is_private and isinstance(event, Message):
                    await event.answer(t(user.lang, "banned"))
                elif isinstance(event, CallbackQuery):
                    await event.answer(t(user.lang, "banned"), show_alert=True)
                return None
            try:
                result = await handler(event, data)
                await session.commit()
                return result
            except Exception:
                await session.rollback()
                raise


class ThrottleMiddleware(BaseMiddleware):
    def __init__(self, rate: int = 6, per: float = 10.0):
        self.rate, self.per = rate, per
        self.hits: dict[int, list[float]] = {}

    async def __call__(self, handler, event, data: dict):
        user = data.get("user")
        if user is None or data.get("is_admin"):
            return await handler(event, data)
        now = time.monotonic()
        hits = [h for h in self.hits.get(user.id, []) if now - h < self.per]
        if len(hits) >= self.rate:
            if len(hits) == self.rate and data.get("is_private"):
                hits.append(now)
                await event.answer(t(user.lang, "slow_down"))
            self.hits[user.id] = hits
            return None
        hits.append(now)
        self.hits[user.id] = hits
        if len(self.hits) > 50_000:
            self.hits = {k: v for k, v in self.hits.items() if v and now - v[-1] < self.per}
        return await handler(event, data)


class SubscriptionMiddleware(BaseMiddleware):
    """Optional: requires joining REQUIRED_CHANNELS (bot must be admin there). Private chats only."""

    def __init__(self, config: Config):
        self.config = config
        self.cache: dict[int, float] = {}
        self.titles: dict[str, tuple[str, str]] = {}

    async def _channel_info(self, bot: Bot, ch: str) -> tuple[str, str]:
        if ch not in self.titles:
            try:
                chat = await bot.get_chat(ch)
                url = f"https://t.me/{chat.username}" if chat.username else (chat.invite_link or "")
                self.titles[ch] = (chat.title or ch, url)
            except Exception as e:  # noqa: BLE001
                log.warning("Cannot get channel %s: %s", ch, e)
                self.titles[ch] = (ch, f"https://t.me/{ch.lstrip('@')}")
        return self.titles[ch]

    async def missing(self, bot: Bot, user_id: int) -> list[str]:
        out = []
        for ch in self.config.required_channels:
            try:
                m = await bot.get_chat_member(ch, user_id)
                if m.status in (ChatMemberStatus.LEFT, ChatMemberStatus.KICKED):
                    out.append(ch)
            except Exception as e:  # noqa: BLE001
                log.warning("Subscription check failed for %s: %s", ch, e)
        return out

    async def __call__(self, handler, event: TelegramObject, data: dict):
        if not self.config.required_channels or data.get("is_admin") or not data.get("is_private"):
            return await handler(event, data)
        user = data.get("user")
        if user is None or (isinstance(event, CallbackQuery) and event.data == "checksub"):
            return await handler(event, data)
        if isinstance(event, Message) and (event.text or "").startswith("/start"):
            return await handler(event, data)  # let people see the welcome first
        now = time.monotonic()
        if now - self.cache.get(user.id, 0) < 600:
            return await handler(event, data)
        bot: Bot = data["bot"]
        missing = await self.missing(bot, user.id)
        if not missing:
            self.cache[user.id] = now
            return await handler(event, data)
        channels = [await self._channel_info(bot, ch) for ch in missing]
        target = event.message if isinstance(event, CallbackQuery) else event
        if isinstance(event, CallbackQuery):
            await event.answer()
        await target.answer(t(user.lang, "must_subscribe"), reply_markup=subscribe_kb(user.lang, channels))
        return None
