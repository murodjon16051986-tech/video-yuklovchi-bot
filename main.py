"""Entry point: webhook on a server (Render), long polling locally."""
import asyncio
import os
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, BotCommandScopeAllPrivateChats
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web

import h_admin
import h_download
import h_music
import h_start
from config import load_config
from db import Database
from downloader import Downloader, Recognizer
from music import Music
from middlewares import DbMiddleware, SubscriptionMiddleware, ThrottleMiddleware

logging.basicConfig(level=logging.INFO, stream=sys.stdout,
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logging.getLogger("aiogram.event").setLevel(logging.WARNING)
log = logging.getLogger("main")

COMMANDS = {
    None: [("start", "Boshlash"), ("help", "Yordam"), ("lang", "Til")],
    "ru": [("start", "Начать"), ("help", "Помощь"), ("lang", "Язык")],
    "en": [("start", "Start"), ("help", "Help"), ("lang", "Language")],
}


def build() -> tuple[Bot, Dispatcher, Database]:
    config = load_config()
    database = Database(config.database_url)
    # long timeout: uploading a 50 MB video can take a while
    bot = Bot(config.bot_token, session=AiohttpSession(timeout=300),
              default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(config=config, database=database)
    dp["dl"] = Downloader(config.max_parallel, config.instagram_cookies, config.youtube_cookies)
    dp["rec"] = Recognizer()
    dp["music"] = Music()

    db_mw = DbMiddleware(database, config)
    sub_mw = SubscriptionMiddleware(config)
    dp["sub_mw"] = sub_mw
    for observer in (dp.message, dp.callback_query):
        observer.outer_middleware(db_mw)
        observer.middleware(sub_mw)
    dp.message.middleware(ThrottleMiddleware(rate=int(os.getenv("THROTTLE_RATE", "6"))))

    dp.include_routers(h_admin.router, h_start.router, h_music.router, h_download.router)

    async def on_startup(bot: Bot):
        await database.init()
        me = await bot.get_me()
        dp["bot_username"] = me.username
        for lang, cmds in COMMANDS.items():
            await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in cmds],
                                      scope=BotCommandScopeAllPrivateChats(), language_code=lang)
        if config.use_webhook:
            await bot.set_webhook(f"{config.webhook_base}/webhook", secret_token=config.webhook_secret,
                                  allowed_updates=dp.resolve_used_update_types(), max_connections=40)
        log.info("Bot @%s started (%s)", me.username, "webhook" if config.use_webhook else "polling")

    async def on_shutdown(bot: Bot):
        await dp["music"].close()
        await database.close()

    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)
    return bot, dp, database


def make_app(bot: Bot, dp: Dispatcher) -> web.Application:
    config = dp["config"]
    app = web.Application()

    async def health(_):
        return web.Response(text="OK — bot is running")

    app.router.add_get("/", health)
    app.router.add_get("/health", health)
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=config.webhook_secret,
                         handle_in_background=True).register(app, path="/webhook")
    setup_application(app, dp, bot=bot)
    return app


def main() -> None:
    bot, dp, _ = build()
    if dp["config"].use_webhook:
        web.run_app(make_app(bot, dp), host="0.0.0.0", port=dp["config"].port)
    else:
        async def run():
            await bot.delete_webhook()
            await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
        asyncio.run(run())


if __name__ == "__main__":
    main()
