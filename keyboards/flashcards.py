from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def flashcard_controls(show_translation: bool) -> InlineKeyboardMarkup:
    flip_text = "➡️ Tarjima" if not show_translation else "⬅️ So'z"

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="⏮️ Oldingi", callback_data="fc:prev"),
                InlineKeyboardButton(text=flip_text, callback_data="fc:flip"),
                InlineKeyboardButton(text="⏭️ Keyingi", callback_data="fc:next"),
            ],
            [InlineKeyboardButton(text="✅ Tugatish", callback_data="fc:exit")],
        ]
    )
