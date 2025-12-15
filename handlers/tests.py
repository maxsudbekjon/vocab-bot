import json
import asyncio
from aiogram import Router, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext

from db.session import async_session
from db.crud_users import get_or_create_user
from db.crud_groups import get_user_groups, get_group_by_id
from db.models import ActiveTest, Group, Word, User
from services.test_engine import generate_test_for_group, finish_test
from methods import get_method
from keyboards.groups import groups_inline_kb
from keyboards.tests import question_keyboard
from keyboards.main import main_menu_kb

router = Router()
TIME_LIMIT_SECONDS = 10


class TestState(StatesGroup):
    choosing_group = State()
    in_test = State()


# -----------------------
#   NATIJA QURILADI
# -----------------------
def _build_result_text(total, correct, mistakes):
    incorrect = total - correct
    percent = round((correct / total) * 100, 1) if total else 0
    mistake_text = ""

    if mistakes:
        mistake_text = "\n\n❌ Xato qilingan so‘zlar:\n"
        for m in mistakes:
            mistake_text += f"• {m['word']} — {m['translation']}\n"

    return (
        "<b>📊 Test natijasi</b>\n\n"
        f"To‘g‘ri: <b>{correct}</b>\n"
        f"Noto‘g‘ri: <b>{incorrect}</b>\n"
        f"Foiz: <b>{percent}%</b>"
        f"{mistake_text}"
    )


# -----------------------
#   TIMEOUT MECHANISM
# -----------------------
async def _question_timeout(
    bot,
    chat_id: int,
    user_id: int,
    test_id: int,
    question_index: int,
    message_id: int,
    state: FSMContext,
):
    await asyncio.sleep(TIME_LIMIT_SECONDS)

    async with async_session() as session:
        test = await session.get(ActiveTest, test_id)
        if not test:
            return

        # User javob bergan bo‘lsa timeout ishlamaydi
        if test.current_index != question_index:
            return

        questions = json.loads(test.questions_json)
        q = questions[test.current_index]

        # FSM mistakes list
        data = await state.get_data()
        mistakes = data.get("mistakes", [])

        word = await session.get(Word, q["word_id"])
        mistakes.append({"word": word.source_text, "translation": word.target_text})
        await state.update_data(mistakes=mistakes)

        # Learning update
        method = get_method(test.method)
        await method.update_after_answer(user_id, word, False, session)

        # Savol xabarini o‘chir
        try:
            await bot.delete_message(chat_id, message_id)
        except TelegramBadRequest:
            pass

        test.current_index += 1
        await session.flush()

        total = len(questions)

        if test.current_index >= total:
            group = await session.get(Group, test.group_id)
            result_obj = await finish_test(session, test, owner_id=group.owner_id)
            await session.commit()

            mistakes = (await state.get_data()).get("mistakes", [])

            result_text = _build_result_text(
                total=result_obj.total_questions,
                correct=result_obj.correct_answers,
                mistakes=mistakes,
            )

            await bot.send_message(chat_id, result_text)
            await bot.send_message(chat_id, "", reply_markup=main_menu_kb())
            await state.clear()

        else:
            await session.commit()
            await _send_question(bot, chat_id, user_id, test, state)


# -----------------------
#   SAVOL YUBORISH
# -----------------------
async def _send_question(bot, chat_id, user_id, test, state):
    questions = json.loads(test.questions_json)
    q = questions[test.current_index]

    text = (
        f"🧪 Savol {test.current_index + 1}/{len(questions)}\n\n"
        f"<b>{q['question']}</b>\n\n"
        f"(Javob berish uchun {TIME_LIMIT_SECONDS} soniya vaqt)"
    )

    kb = question_keyboard(test.id, test.current_index, q["options"])

    msg = await bot.send_message(chat_id, text, reply_markup=kb)

    asyncio.create_task(
        _question_timeout(
            bot,
            chat_id,
            user_id,
            test.id,
            test.current_index,
            msg.message_id,
            state,
        )
    )


# -----------------------
#   TEST BOSHLASH
# -----------------------
@router.message(F.text == "🧪 Test boshlash")
async def test_start(message: Message, state: FSMContext):
    async with async_session() as session:
        groups = await get_user_groups(session, message.from_user.id)

    if not groups:
        await message.answer("Avval guruh yarating va so‘z qo‘shing.", reply_markup=main_menu_kb())
        return

    await state.set_state(TestState.choosing_group)
    await message.answer(
        "Qaysi guruh bo‘yicha test qilamiz?",
        reply_markup=groups_inline_kb(groups, "test"),
    )


# -----------------------
#   GURUH TANLASH
# -----------------------
@router.callback_query(F.data.startswith("test:"), TestState.choosing_group)
async def test_choose(call: CallbackQuery, state: FSMContext):
    group_id = int(call.data.split(":")[1])

    async with async_session() as session:
        user = await get_or_create_user(session, call.from_user.id, call.message.chat.id)
        group = await get_group_by_id(session, group_id)
        method_name = user.current_method or "spaced_repetition"

        test = await generate_test_for_group(session, user.id, group, method_name)
        await session.commit()

    if not test:
        await call.message.edit_text("Bu guruhda so‘z yo‘q.")
        await state.clear()
        await call.answer()
        return

    await state.set_state(TestState.in_test)
    await state.update_data(test_id=test.id, mistakes=[])

    await call.message.edit_text("Test boshlandi!")
    await _send_question(call.bot, call.message.chat.id, call.from_user.id, test, state)
    await call.answer()


# -----------------------
#   JAVOB QABUL QILISH
# -----------------------
@router.callback_query(F.data.startswith("ans:"), TestState.in_test)
async def handle_answer(call: CallbackQuery, state: FSMContext):
    _, test_id_str, _, selected_str = call.data.split(":")
    test_id = int(test_id_str)
    selected_idx = int(selected_str)

    chat_id = call.message.chat.id

    async with async_session() as session:
        test = await session.get(ActiveTest, test_id)
        if not test:
            await call.answer("Test topilmadi.", show_alert=True)
            await state.clear()
            return

        questions = json.loads(test.questions_json)
        q = questions[test.current_index]
        total = len(questions)

        is_correct = selected_idx == q["correct_index"]

        if not is_correct:
            data = await state.get_data()
            mistakes = data.get("mistakes", [])
            word = await session.get(Word, q["word_id"])
            mistakes.append({"word": word.source_text, "translation": word.target_text})
            await state.update_data(mistakes=mistakes)

        if is_correct:
            test.correct_count += 1

        word = await session.get(Word, q["word_id"])
        method = get_method(test.method)
        await method.update_after_answer(call.from_user.id, word, is_correct, session)

        try:
            await call.message.delete()
        except TelegramBadRequest:
            pass

        test.current_index += 1
        await session.flush()

        if test.current_index >= total:
            group = await session.get(Group, test.group_id)
            result_obj = await finish_test(session, test, owner_id=group.owner_id)
            await session.commit()

            mistakes = (await state.get_data()).get("mistakes", [])

            txt = _build_result_text(
                total=result_obj.total_questions,
                correct=result_obj.correct_answers,
                mistakes=mistakes,
            )

            await call.bot.send_message(chat_id, txt)
            await call.bot.send_message(chat_id, "", reply_markup=main_menu_kb())

            if group.owner_id != call.from_user.id:
                owner = await session.get(User, group.owner_id)
                if owner:
                    await call.bot.send_message(
                        owner.chat_id,
                        "👨‍🎓 Siz yaratgan test bo‘yicha yangi natija:\n"
                        f"Guruh: {group.title}\n"
                        f"Foydalanuvchi: {call.from_user.full_name}\n"
                        f"Natija: {result_obj.correct_answers}/{result_obj.total_questions}",
                    )

            await state.clear()
        else:
            await session.commit()
            await _send_question(call.bot, chat_id, call.from_user.id, test, state)

    await call.answer()
