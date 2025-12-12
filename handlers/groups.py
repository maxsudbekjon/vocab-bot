from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext

from db.session import async_session
from db.crud_users import get_or_create_user
from db.crud_groups import create_group, get_user_groups, get_group_by_code
from keyboards.main import main_menu_kb

router = Router()

class CreateGroupState(StatesGroup):
    waiting_title = State()

@router.message(F.text == "➕ Guruh yaratish")
async def create_group_start(message: Message, state: FSMContext):
    await state.set_state(CreateGroupState.waiting_title)
    await message.answer("Yangi guruh nomini kiriting:")

@router.message(CreateGroupState.waiting_title)
async def create_group_finish(message: Message, state: FSMContext):
    title = message.text.strip()
    async with async_session() as session:
        user = await get_or_create_user(session, message.from_user.id, message.chat.id)
        group = await create_group(session, user.id, title)
        await session.commit()
    await state.clear()
    await message.answer(
        f"✅ Guruh yaratildi: <b>{group.title}</b>\n"
        f"Guruh kodingiz: <code>{group.code}</code>",
        reply_markup=main_menu_kb(),
    )

@router.message(F.text == "📚 Mening guruhlarim")
async def my_groups(message: Message):
    async with async_session() as session:
        groups = await get_user_groups(session, message.from_user.id)
    if not groups:
        await message.answer("Sizda hali guruhlar yo'q.", reply_markup=main_menu_kb())
        return

    lines = ["📚 Siz yaratgan guruhlar:"]
    for g in groups:
        lines.append(f"- {g.title} (kod: <code>{g.code}</code>)")
    await message.answer("\n".join(lines), reply_markup=main_menu_kb())

@router.message(F.text.startswith("/join"))
async def join_group(message: Message):
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Foydalanish: <code>/join ABC123</code>")
        return
    code = parts[1].strip().upper()
    async with async_session() as session:
        group = await get_group_by_code(session, code)
    if not group:
        await message.answer("Bunday kodli guruh topilmadi.")
        return
    await message.answer(
        f"✅ '{group.title}' guruhiga muvaffaqiyatli ulanish mumkin.\n"
        "Endi shu guruh kodini ishlatib so'zlarni yodlashingiz va test qilishingiz mumkin."
    )
