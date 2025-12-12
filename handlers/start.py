from aiogram import Router
from aiogram.types import Message
from aiogram.filters import CommandStart
from db.session import async_session
from db.crud_users import get_or_create_user
from keyboards.main import main_menu_kb

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message):
    async with async_session() as session:
        await get_or_create_user(session, message.from_user.id, message.chat.id)
        await session.commit()

    await message.answer(
        "Assalomu alaykum! 👋\n"
        "Bu bot orqali ingliz so'zlarini turli metodlar bilan yodlashingiz mumkin.",
        reply_markup=main_menu_kb(),
    )
