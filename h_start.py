import time
from html import escape

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart, MagicData
from aiogram.types import CallbackQuery, Message

import db
from keyboards import lang_kb, main_menu
from texts import LANGS, all_variants, t

router = Router(name="start")
router.message.filter(MagicData(F.is_private))


@router.message(CommandStart())
async def start(message: Message, user: db.User, is_admin: bool):
    await message.answer(t(user.lang, "welcome", name=escape(user.first_name or "")),
                         reply_markup=main_menu(user.lang, is_admin))


@router.message(Command("help"))
@router.message(F.text.in_(all_variants("btn_help")))
async def help_(message: Message, user: db.User, is_admin: bool):
    await message.answer(t(user.lang, "help"), reply_markup=main_menu(user.lang, is_admin))


@router.message(Command("lang"))
@router.message(F.text.in_(all_variants("btn_lang")))
async def lang_menu(message: Message, user: db.User):
    await message.answer(t(user.lang, "choose_lang"), reply_markup=lang_kb())


@router.callback_query(F.data.startswith("lang:"))
async def set_lang(call: CallbackQuery, user: db.User, is_admin: bool):
    code = call.data.split(":", 1)[1]
    if code in LANGS:
        user.lang = code
    await call.answer(t(user.lang, "lang_set"))
    await call.message.delete()
    await call.message.answer(t(user.lang, "lang_set"), reply_markup=main_menu(user.lang, is_admin))


@router.callback_query(F.data == "checksub")
async def check_sub(call: CallbackQuery, user: db.User, bot: Bot, sub_mw):
    if await sub_mw.missing(bot, user.id):
        await call.answer(t(user.lang, "sub_not_yet"), show_alert=True)
        return
    sub_mw.cache[user.id] = time.monotonic()
    await call.answer()
    await call.message.edit_text(t(user.lang, "sub_ok"))
