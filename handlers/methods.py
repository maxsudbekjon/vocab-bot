from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from db.session import async_session
from db.crud_users import get_or_create_user
from db.models import User
from keyboards.methods import methods_inline_kb

router = Router()

@router.message(F.text == "⚙️ Method tanlash")
async def choose_method(message: Message):
    await message.answer("Qaysi metod bo'yicha ishlamoqchisiz?", reply_markup=methods_inline_kb())

@router.callback_query(F.data.startswith("method:"))
async def set_method(call: CallbackQuery):
    key = call.data.split(":")[1]
    async with async_session() as session:
        user = await get_or_create_user(session, call.from_user.id, call.message.chat.id)
        user.current_method = key
        await session.commit()
    await call.answer("Metod tanlandi")
    await call.message.edit_text(f"✅ Metod tanlandi: <code>{key}</code>")
