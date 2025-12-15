import random
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext

from db.session import async_session
from db.crud_groups import get_group_by_id, get_user_groups
from db.crud_words import get_group_words
from keyboards.groups import groups_inline_kb
from keyboards.main import main_menu_kb
from keyboards.flashcards import flashcard_controls

router = Router()


class WordListState(StatesGroup):
    choosing_group = State()
    waiting_count = State()


class FlashcardState(StatesGroup):
    choosing_group = State()
    choosing_direction = State()
    waiting_count = State()
    in_cards = State()


def _normalize_count(raw: str, max_limit: int = 50) -> int | None:
    if not raw.isdigit():
        return None
    value = int(raw)
    if value <= 0:
        return None
    return min(value, max_limit)


def _format_list_text(group_title: str, words: list[tuple[str, str]]) -> str:
    lines = [f"📄 <b>{group_title}</b> guruhidan {len(words)} ta so'z:"]
    for idx, (src, tgt) in enumerate(words, 1):
        lines.append(f"{idx}. {src} — {tgt}")
    return "\n".join(lines)


def _flashcard_text(group_title: str, cards: list[dict], index: int, show_translation: bool) -> str:
    card = cards[index]
    header = f"🎴 Kartochka {index + 1}/{len(cards)} — {group_title}"

    if show_translation:
        body = (
            f"Oldi: <b>{card['front']}</b>\n"
            f"Orqa: <b>{card['back']}</b>"
        )
    else:
        body = f"Oldi: <b>{card['front']}</b>\n\n➡️ Orqa tarafini ko'rish uchun tugmani bosing."

    return f"{header}\n\n{body}"


# -----------------------
#   RO'YXAT KO'RINISHI
# -----------------------
@router.message(F.text == "📄 So'zlar ro'yxati")
async def word_list_start(message: Message, state: FSMContext):
    async with async_session() as session:
        groups = await get_user_groups(session, message.from_user.id)

    if not groups:
        await message.answer("Avval guruh yarating va so'z qo'shing.", reply_markup=main_menu_kb())
        return

    await state.set_state(WordListState.choosing_group)
    await message.answer(
        "Qaysi guruhdagi so'zlarni ro'yxatda ko'rsataman?",
        reply_markup=groups_inline_kb(groups, "wlist"),
    )


@router.callback_query(F.data.startswith("wlist:"), WordListState.choosing_group)
async def word_list_choose_group(call: CallbackQuery, state: FSMContext):
    group_id = int(call.data.split(":")[1])
    await state.update_data(list_group_id=group_id)
    await state.set_state(WordListState.waiting_count)

    await call.message.edit_text("Nechta so'z chiqaray? Son yuboring (1-50).")
    await call.answer()


@router.message(WordListState.waiting_count)
async def word_list_show(message: Message, state: FSMContext):
    count = _normalize_count(message.text)
    if count is None:
        await message.answer("Faqat 1 dan katta son yuboring (maksimal 50).")
        return

    data = await state.get_data()
    group_id = data.get("list_group_id")

    async with async_session() as session:
        group = await get_group_by_id(session, group_id)
        words = await get_group_words(session, group_id)

    if not group:
        await state.clear()
        await message.answer("Guruh topilmadi.", reply_markup=main_menu_kb())
        return

    if not words:
        await state.clear()
        await message.answer("Bu guruhda hali so'z yo'q.", reply_markup=main_menu_kb())
        return

    random.shuffle(words)
    selected = words[:count]
    pairs = [(w.source_text, w.target_text) for w in selected]

    await state.clear()
    await message.answer(_format_list_text(group.title, pairs), reply_markup=main_menu_kb())


# -----------------------
#   KARTOCHKA REJIMI
# -----------------------
@router.message(F.text == "🃏 Kartochkalar")
async def flashcard_start(message: Message, state: FSMContext):
    async with async_session() as session:
        groups = await get_user_groups(session, message.from_user.id)

    if not groups:
        await message.answer("Avval guruh yarating va so'z qo'shing.", reply_markup=main_menu_kb())
        return

    await state.set_state(FlashcardState.choosing_group)
    await message.answer(
        "Kartochkalar uchun guruh tanlang:",
        reply_markup=groups_inline_kb(groups, "fcg"),
    )


@router.callback_query(F.data.startswith("fcg:"), FlashcardState.choosing_group)
async def flashcard_choose_group(call: CallbackQuery, state: FSMContext):
    group_id = int(call.data.split(":")[1])
    await state.update_data(flash_group_id=group_id)
    await state.set_state(FlashcardState.choosing_direction)

    kb = [
        [
            {"text": "So'z → Tarjima", "data": "fcd:src"},
            {"text": "Tarjima → So'z", "data": "fcd:trg"},
        ]
    ]
    inline_rows = [
        [InlineKeyboardButton(text=btn["text"], callback_data=btn["data"]) for btn in row]
        for row in kb
    ]

    await call.message.edit_text(
        "Kartochkalarda qaysi tomon oldinda bo'lsin?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=inline_rows),
    )
    await call.answer()


@router.callback_query(F.data.startswith("fcd:"), FlashcardState.choosing_direction)
async def flashcard_choose_direction(call: CallbackQuery, state: FSMContext):
    direction = call.data.split(":")[1]
    front_is_source = direction == "src"

    await state.update_data(front_is_source=front_is_source)
    await state.set_state(FlashcardState.waiting_count)

    await call.message.edit_text("Nechta so'zdan kartochka yasaymiz? Son yuboring (1-50).")
    await call.answer()


@router.message(FlashcardState.waiting_count)
async def flashcard_prepare(message: Message, state: FSMContext):
    count = _normalize_count(message.text)
    if count is None:
        await message.answer("Faqat 1 dan katta son yuboring (maksimal 50).")
        return

    data = await state.get_data()
    group_id = data.get("flash_group_id")
    front_is_source = data.get("front_is_source", True)

    async with async_session() as session:
        group = await get_group_by_id(session, group_id)
        words = await get_group_words(session, group_id)

    if not group:
        await state.clear()
        await message.answer("Guruh topilmadi.", reply_markup=main_menu_kb())
        return

    if not words:
        await state.clear()
        await message.answer("Bu guruhda hali so'z yo'q.", reply_markup=main_menu_kb())
        return

    random.shuffle(words)
    selected = words[:count]
    cards = []
    for w in selected:
        if front_is_source:
            cards.append({"front": w.source_text, "back": w.target_text})
        else:
            cards.append({"front": w.target_text, "back": w.source_text})

    await state.update_data(
        cards=cards,
        current_index=0,
        show_translation=False,
        group_title=group.title,
    )
    await state.set_state(FlashcardState.in_cards)

    await message.answer(
        _flashcard_text(group.title, cards, 0, False),
        reply_markup=flashcard_controls(False),
    )


@router.callback_query(F.data.startswith("fc:"), FlashcardState.in_cards)
async def flashcard_navigate(call: CallbackQuery, state: FSMContext):
    action = call.data.split(":")[1]
    data = await state.get_data()

    cards: list[dict] = data.get("cards", [])
    group_title = data.get("group_title", "")
    index = data.get("current_index", 0)
    show_translation = data.get("show_translation", False)

    if not cards:
        await state.clear()
        await call.message.edit_text("Kartochka topilmadi.")
        await call.message.answer("", reply_markup=main_menu_kb())
        await call.answer()
        return

    if action == "flip":
        show_translation = not show_translation
    elif action == "next":
        if index + 1 >= len(cards):
            await call.answer("Oxirgi karta.", show_alert=False)
            return
        index += 1
        show_translation = False
    elif action == "prev":
        if index == 0:
            await call.answer("Birinchi karta.", show_alert=False)
            return
        index -= 1
        show_translation = False
    elif action == "exit":
        await state.clear()
        await call.message.edit_text("Kartochkalar yakunlandi.")
        await call.message.answer("", reply_markup=main_menu_kb())
        await call.answer()
        return
    else:
        await call.answer()
        return

    await state.update_data(current_index=index, show_translation=show_translation)

    await call.message.edit_text(
        _flashcard_text(group_title, cards, index, show_translation),
        reply_markup=flashcard_controls(show_translation),
    )
    await call.answer()
