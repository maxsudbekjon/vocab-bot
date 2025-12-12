from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from db.models import Group

def groups_inline_kb(groups: list[Group], callback_prefix: str) -> InlineKeyboardMarkup:
    buttons = []
    for g in groups:
        buttons.append(
            [InlineKeyboardButton(text=f"{g.title}", callback_data=f"{callback_prefix}:{g.id}")]
        )
    return InlineKeyboardMarkup(inline_keyboard=buttons)
