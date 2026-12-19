from urllib.parse import quote_plus

from aiogram.types import (
    InlineKeyboardButton as IB, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup,
)

from texts import LANGS, t


def main_menu(lang: str, is_admin: bool = False) -> ReplyKeyboardMarkup:
    rows = [[KeyboardButton(text=t(lang, "btn_help")), KeyboardButton(text=t(lang, "btn_lang"))]]
    if is_admin:  # only admins ever get this button
        rows.insert(0, [KeyboardButton(text=t(lang, "btn_stats"))])
    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True, is_persistent=True,
        input_field_placeholder="https://instagram.com/reel/...",
    )


def media_kb(lang: str, media_id: int, with_song: bool = True) -> InlineKeyboardMarkup:
    row = []
    if with_song:
        row.append(IB(text=t(lang, "btn_song"), callback_data=f"song:{media_id}"))
    row.append(IB(text=t(lang, "btn_mp3"), callback_data=f"mp3:{media_id}"))
    return InlineKeyboardMarkup(inline_keyboard=[row])


def song_kb(lang: str, song: dict, media_id: int) -> InlineKeyboardMarkup:
    q = quote_plus(f"{song['artist']} {song['title']}")
    rows = [
        [IB(text=t(lang, "btn_youtube"), url=f"https://www.youtube.com/results?search_query={q}"),
         IB(text=t(lang, "btn_spotify"), url=f"https://open.spotify.com/search/{q}")],
    ]
    extra = []
    if song.get("apple"):
        extra.append(IB(text=t(lang, "btn_apple"), url=song["apple"]))
    if song.get("shazam"):
        extra.append(IB(text=t(lang, "btn_shazam"), url=song["shazam"]))
    if extra:
        rows.append(extra)
    rows.append([IB(text=t(lang, "btn_find_track"), callback_data=f"sq:{media_id}"),
                 IB(text=t(lang, "btn_mp3"), callback_data=f"mp3:{media_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def results_kb(tracks: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for i, tr in enumerate(tracks, 1):
        d = tr.get("duration") or 0
        dur = f" · {d // 60}:{d % 60:02d}" if d else ""
        label = f"{i}. {tr['artist']} — {tr['title']}{dur}"
        rows.append([IB(text=label[:60], callback_data=f"trk:{tr['id']}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def track_kb(lang: str, tr: dict) -> InlineKeyboardMarkup:
    q = quote_plus(f"{tr['artist']} {tr['title']}")
    rows = [[IB(text=t(lang, "btn_youtube"), url=f"https://www.youtube.com/results?search_query={q}"),
             IB(text=t(lang, "btn_spotify"), url=f"https://open.spotify.com/search/{q}")]]
    if tr.get("link"):
        rows.append([IB(text=t(lang, "btn_deezer" if tr.get("source") == "deezer" else "btn_apple"), url=tr["link"])])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def lang_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[IB(text=v, callback_data=f"lang:{k}")] for k, v in LANGS.items()])


def subscribe_kb(lang: str, channels: list[tuple[str, str]]) -> InlineKeyboardMarkup:
    rows = [[IB(text=f"{t(lang, 'btn_join')} {title}", url=url)] for title, url in channels]
    rows.append([IB(text=t(lang, "btn_check_sub"), callback_data="checksub")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [IB(text="📊 Statistika", callback_data="adm:stats")],
        [IB(text="📣 Xabar tarqatish", callback_data="adm:bc_help")],
    ])
