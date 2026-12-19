import hashlib
import os
from dataclasses import dataclass, field


def _ids(value: str) -> list[int]:
    out = []
    for part in (value or "").replace(";", ",").split(","):
        part = part.strip()
        if part.lstrip("-").isdigit():
            out.append(int(part))
    return out


def _list(value: str) -> list[str]:
    return [p.strip() for p in (value or "").replace(";", ",").split(",") if p.strip()]


@dataclass
class Config:
    bot_token: str
    admin_ids: list[int] = field(default_factory=list)
    database_url: str = "sqlite+aiosqlite:///bot.db"
    # Webhook mode is used when a public URL is known (Render sets RENDER_EXTERNAL_URL itself)
    webhook_base: str = ""
    webhook_secret: str = ""
    port: int = 8080
    # Channels users must join before using the bot, e.g. "@mychannel,@other"
    required_channels: list[str] = field(default_factory=list)
    max_parallel: int = 2
    # Optional Netscape cookie files contents (helps when Instagram/YouTube block the server)
    instagram_cookies: str = ""
    youtube_cookies: str = ""

    @property
    def use_webhook(self) -> bool:
        return bool(self.webhook_base)


def _load_dotenv(path: str = ".env") -> None:
    """Minimal .env reader for local runs (real env vars always win)."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _cookies(name: str) -> str:
    """Cookie file contents from an env var or a Render Secret File (/etc/secrets/<name>_cookies.txt)."""
    value = os.getenv(f"{name.upper()}_COOKIES", "")
    for path in (f"/etc/secrets/{name}_cookies.txt", f"{name}_cookies.txt"):
        if not value and os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                value = f.read()
    return value


def load_config() -> Config:
    _load_dotenv()
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit("BOT_TOKEN environment variable is required (get it from @BotFather)")
    admins = _ids(os.getenv("ADMIN_IDS", ""))
    base = (os.getenv("WEBHOOK_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").strip().rstrip("/")
    if os.getenv("USE_POLLING", "").lower() in ("1", "true", "yes"):
        base = ""
    return Config(
        bot_token=token,
        admin_ids=admins,
        database_url=os.getenv("DATABASE_URL", "").strip() or "sqlite+aiosqlite:///bot.db",
        webhook_base=base,
        # Derived from the token so it stays stable across restarts unless set explicitly
        webhook_secret=os.getenv("WEBHOOK_SECRET", "").strip()
        or hashlib.sha256(token.encode()).hexdigest()[:32],
        port=int(os.getenv("PORT", "8080")),
        required_channels=_list(os.getenv("REQUIRED_CHANNELS", "")),
        max_parallel=int(os.getenv("MAX_PARALLEL", "2")),
        instagram_cookies=_cookies("instagram"),
        youtube_cookies=_cookies("youtube"),
    )
