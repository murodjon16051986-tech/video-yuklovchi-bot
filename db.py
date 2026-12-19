"""Database: users, a cache of already-sent files (Telegram file_id) and events for admin stats."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy import BigInteger, Boolean, DateTime, Integer, String, Text, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

ID = BigInteger().with_variant(Integer, "sqlite")


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    username: Mapped[str | None] = mapped_column(String(64))
    first_name: Mapped[str] = mapped_column(String(128), default="")
    lang: Mapped[str] = mapped_column(String(2), default="uz")
    is_banned: Mapped[bool] = mapped_column(Boolean, default=False)
    blocked_bot: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
    last_active: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)


class Chat(Base):
    """Groups the bot was added to (for stats and broadcast)."""
    __tablename__ = "chats"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    title: Mapped[str] = mapped_column(String(256), default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Media(Base):
    """One downloaded link. file_id lets us resend instantly without downloading again."""
    __tablename__ = "media"
    id: Mapped[int] = mapped_column(ID, primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String(512), unique=True, index=True)
    url: Mapped[str] = mapped_column(Text)
    platform: Mapped[str] = mapped_column(String(16))
    title: Mapped[str] = mapped_column(String(512), default="")
    video_file_id: Mapped[str | None] = mapped_column(String(256))
    audio_file_id: Mapped[str | None] = mapped_column(String(256))
    song_json: Mapped[str | None] = mapped_column(Text)  # cached recognition result ("{}" = not found)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Event(Base):
    __tablename__ = "events"
    id: Mapped[int] = mapped_column(ID, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    kind: Mapped[str] = mapped_column(String(16), index=True)  # video|audio|song|song_miss|error
    platform: Mapped[str] = mapped_column(String(16), default="")
    cached: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)


# ------------------------------------------------------------------ engine

def normalize_db_url(url: str) -> tuple[str, dict]:
    connect_args: dict = {}
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://"):]
    if url.startswith("postgresql+asyncpg://"):
        parts = urlsplit(url)
        query = dict(parse_qsl(parts.query))
        ssl = query.pop("sslmode", None) or query.pop("ssl", None)
        query.pop("channel_binding", None)
        if ssl and ssl != "disable":
            connect_args["ssl"] = "require"
        connect_args["statement_cache_size"] = 0
        url = urlunsplit(parts._replace(query=urlencode(query)))
    return url, connect_args


class Database:
    def __init__(self, url: str):
        url, connect_args = normalize_db_url(url)
        kwargs = {"pool_pre_ping": True}
        if url.startswith("postgresql"):
            kwargs.update(pool_size=5, max_overflow=5, pool_recycle=240)
        self.engine = create_async_engine(url, connect_args=connect_args, **kwargs)
        self.sessionmaker = async_sessionmaker(self.engine, expire_on_commit=False)

    async def init(self) -> None:
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def close(self) -> None:
        await self.engine.dispose()


# ------------------------------------------------------------------ queries

async def get_or_create_user(s: AsyncSession, tg_user, lang: str) -> tuple[User, bool]:
    user = await s.get(User, tg_user.id)
    if user is None:
        user = User(id=tg_user.id, username=tg_user.username, first_name=(tg_user.first_name or "")[:128],
                    lang=lang, is_banned=False, blocked_bot=False, created_at=utcnow(), last_active=utcnow())
        s.add(user)
        await s.flush()
        return user, True
    user.username = tg_user.username
    user.first_name = (tg_user.first_name or "")[:128]
    user.last_active = utcnow()
    user.blocked_bot = False
    return user, False


async def touch_chat(s: AsyncSession, chat_id: int, title: str) -> None:
    chat = await s.get(Chat, chat_id)
    if chat is None:
        s.add(Chat(id=chat_id, title=(title or "")[:256], active=True, created_at=utcnow()))
    else:
        chat.active = True


async def get_media(s: AsyncSession, key: str) -> Media | None:
    return (await s.execute(select(Media).where(Media.key == key))).scalar_one_or_none()


async def get_or_create_media(s: AsyncSession, key: str, url: str, platform: str) -> Media:
    m = await get_media(s, key)
    if m is None:
        m = Media(key=key, url=url, platform=platform, title="", created_at=utcnow())
        s.add(m)
        await s.flush()
    return m


async def add_event(s: AsyncSession, user_id: int, kind: str, platform: str = "", cached: bool = False) -> None:
    s.add(Event(user_id=user_id, kind=kind, platform=platform, cached=cached, created_at=utcnow()))


def song_of(m: Media) -> dict | None:
    return json.loads(m.song_json) if m.song_json else None


async def stats(s: AsyncSession) -> dict:
    now = utcnow()
    d1, d7, d30 = now - timedelta(days=1), now - timedelta(days=7), now - timedelta(days=30)
    u = lambda *w: s.scalar(select(func.count(User.id)).where(*w))  # noqa: E731
    e = lambda *w: s.scalar(select(func.count(Event.id)).where(*w))  # noqa: E731
    by_platform = dict((await s.execute(
        select(Event.platform, func.count(Event.id)).where(Event.kind == "video").group_by(Event.platform))).all())
    by_platform_1d = dict((await s.execute(
        select(Event.platform, func.count(Event.id)).where(Event.kind == "video", Event.created_at >= d1)
        .group_by(Event.platform))).all())
    users_1d = await s.scalar(select(func.count(func.distinct(Event.user_id))).where(Event.created_at >= d1))
    return {
        "users": await u(), "new_1d": await u(User.created_at >= d1), "new_7d": await u(User.created_at >= d7),
        "active_1d": await u(User.last_active >= d1), "active_7d": await u(User.last_active >= d7),
        "active_30d": await u(User.last_active >= d30),
        "using_1d": users_1d or 0,
        "blocked": await u(User.blocked_bot.is_(True)),
        "groups": await s.scalar(select(func.count(Chat.id)).where(Chat.active.is_(True))),
        "videos": await e(Event.kind == "video"), "videos_1d": await e(Event.kind == "video", Event.created_at >= d1),
        "audios": await e(Event.kind == "audio"),
        "songs": await e(Event.kind == "song"), "song_miss": await e(Event.kind == "song_miss"),
        "errors_1d": await e(Event.kind == "error", Event.created_at >= d1),
        "cached": await e(Event.cached.is_(True)),
        "searches": await e(Event.kind == "search"),
        "searches_1d": await e(Event.kind == "search", Event.created_at >= d1),
        "tracks": await e(Event.kind == "track"),
        "by_platform": by_platform, "by_platform_1d": by_platform_1d,
    }


async def broadcast_targets(s: AsyncSession) -> list[int]:
    q = select(User.id).where(User.blocked_bot.is_(False), User.is_banned.is_(False))
    return list((await s.execute(q)).scalars())


async def mark_blocked_bot(s: AsyncSession, user_id: int) -> None:
    await s.execute(update(User).where(User.id == user_id).values(blocked_bot=True))
