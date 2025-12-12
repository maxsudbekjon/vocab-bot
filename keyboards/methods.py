from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from methods import list_methods

def methods_inline_kb() -> InlineKeyboardMarkup:
    buttons = []
    for key, title in list_methods():
        buttons.append([InlineKeyboardButton(text=title, callback_data=f"method:{key}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)
