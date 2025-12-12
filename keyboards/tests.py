from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import json

def question_keyboard(test_id: int, question_index: int, options: list[str]) -> InlineKeyboardMarkup:
    rows = []
    for idx, opt in enumerate(options):
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{idx + 1}) {opt}",
                    callback_data=f"ans:{test_id}:{question_index}:{idx}",
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)
