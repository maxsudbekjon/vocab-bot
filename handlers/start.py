from aiogram import Router
from aiogram.types import Message
from aiogram.filters import CommandStart

from db.session import async_session
from db.crud_users import get_or_create_user
from db.models import UserReviewSettings
from keyboards.main import main_menu_kb

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    async with async_session() as session:
        # 1️⃣ user yaratamiz yoki olamiz
        user = await get_or_create_user(
            session,
            message.from_user.id,
            message.chat.id
        )

        # 2️⃣ review settings bor-yo‘qligini tekshiramiz
        settings = await session.get(UserReviewSettings, user.id)
        if not settings:
            settings = UserReviewSettings(
                user_id=user.id,
                review_slots=["08:00", "12:00", "18:00"],  # default vaqtlar
            )
            session.add(settings)

        await session.commit()

    # 3️⃣ javob
    await message.answer(
        "Assalomu alaykum! 👋\n\n"
        "Bu bot orqali ingliz so‘zlarini turli metodlar bilan yodlashingiz mumkin.\n"
        "🧪 Test boshlash orqali yodlashni boshlang.",
        reply_markup=main_menu_kb(),
    )
