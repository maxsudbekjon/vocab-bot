from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

def main_menu_kb() -> ReplyKeyboardMarkup:
    kb = [
        [KeyboardButton(text="📚 Mening guruhlarim"), KeyboardButton(text="➕ Guruh yaratish")],
        [KeyboardButton(text="➕ So'z qo'shish"), KeyboardButton(text="🧪 Test boshlash")],
        [KeyboardButton(text="📄 So'zlar ro'yxati"), KeyboardButton(text="🃏 Kartochkalar")],
        [KeyboardButton(text="⚙️ Method tanlash")],
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
