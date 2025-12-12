from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext

from db.session import async_session
from db.crud_users import get_or_create_user
from db.crud_groups import get_user_groups, get_group_by_id
from db.crud_words import add_word
from keyboards.groups import groups_inline_kb
from keyboards.main import main_menu_kb

router = Router()


class AddWordsState(StatesGroup):
    choosing_group = State()
    waiting_source_word = State()
    waiting_target_word = State()


# Boshlash
@router.message(F.text == "➕ So'z qo'shish")
async def add_words_start(message: Message, state: FSMContext):
    async with async_session() as session:
        groups = await get_user_groups(session, message.from_user.id)

    if not groups:
        await message.answer("Avval guruh yarating.", reply_markup=main_menu_kb())
        return

    await state.set_state(AddWordsState.choosing_group)
    await message.answer(
        "Qaysi guruhga so'z qo'shmoqchisiz?",
        reply_markup=groups_inline_kb(groups, callback_prefix="addw"),
    )


# Guruh tanlandi
@router.callback_query(F.data.startswith("addw:"), AddWordsState.choosing_group)
async def add_words_choose_group(call: CallbackQuery, state: FSMContext):
    group_id = int(call.data.split(":")[1])
    await state.update_data(group_id=group_id)

    await state.set_state(AddWordsState.waiting_source_word)
    await call.message.edit_text(
        "Chet tilidagi so'zni yuboring."
    )
    await call.answer()


# 1 — Chet tilidagi so‘zni qabul qilish
@router.message(AddWordsState.waiting_source_word)
async def add_source_word(message: Message, state: FSMContext):
    if message.text == "/finish":
        await state.clear()
        await message.answer("So'z qo'shish yakunlandi.", reply_markup=main_menu_kb())
        return

    await state.update_data(source_word=message.text.strip())
    await state.set_state(AddWordsState.waiting_target_word)

    await message.answer(
        "Endi o'zbek tilidagi tarjimasini yuboring"
    )


# 2 — Tarjimani qabul qilish → DB ga yozish → yana boshiga qaytish
@router.message(AddWordsState.waiting_target_word)
async def add_target_word(message: Message, state: FSMContext):
    if message.text == "/finish":
        await state.clear()
        await message.answer("So'z qo'shish tugatildi.", reply_markup=main_menu_kb())
        return

    data = await state.get_data()
    source = data["source_word"]
    target = message.text.strip()
    group_id = data["group_id"]

    async with async_session() as session:
        user = await get_or_create_user(session, message.from_user.id, message.chat.id)
        await add_word(session, user.id, group_id, source, target)
        await session.commit()

    # Yangi so‘z qo‘shildi → yana yangi source so‘z so‘raymiz
    await state.set_state(AddWordsState.waiting_source_word)
    await message.answer(
        f"✅ So'z qo'shildi: <b>{source}</b> — <b>{target}</b>\n\n"
        "Yana chet tilidagi so'zni yuboring yoki /finish deb yakunlang."
    )
