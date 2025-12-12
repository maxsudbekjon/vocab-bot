import json
import random
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from db.models import Word, ActiveTest, Group, TestResult
from methods import get_method

def build_question(word: Word, wrong_options: list[Word]) -> dict:
    options = [word.target_text] + [w.target_text for w in wrong_options]
    random.shuffle(options)
    correct_index = options.index(word.target_text)
    return {
        "word_id": word.id,
        "question": word.source_text,
        "options": options,
        "correct_index": correct_index,
    }

async def generate_test_for_group(
    session: AsyncSession,
    user_id: int,
    group: Group,
    method_name: str,
    num_questions: int = 10,
) -> ActiveTest | None:
    result = await session.execute(select(Word).where(Word.group_id == group.id))
    words: list[Word] = result.scalars().all()
    if not words:
        return None

    method = get_method(method_name)
    selected_words = await method.select_words_for_test(user_id, words, session)
    if not selected_words:
        selected_words = words
    selected_words = selected_words[:num_questions]

    questions = []
    for w in selected_words:
        wrong_candidates = [x for x in words if x.id != w.id]
        if len(wrong_candidates) >= 3:
            wrong_options = random.sample(wrong_candidates, 3)
        else:
            wrong_options = wrong_candidates
        questions.append(build_question(w, wrong_options))

    questions_json = json.dumps(questions, ensure_ascii=False)

    # eski testlarni o'chiramiz
    await session.execute(
        ActiveTest.__table__.delete().where(ActiveTest.user_id == user_id)
    )

    test = ActiveTest(
        user_id=user_id,
        group_id=group.id,
        method=method_name,
        questions_json=questions_json,
        current_index=0,
        correct_count=0,
    )
    session.add(test)
    await session.flush()
    return test

async def finish_test(
    session: AsyncSession,
    test: ActiveTest,
    owner_id: int,
) -> TestResult:
    questions = json.loads(test.questions_json)
    total_questions = len(questions)
    result_obj = TestResult(
        group_id=test.group_id,
        owner_id=owner_id,
        user_id=test.user_id,
        total_questions=total_questions,
        correct_answers=test.correct_count,
    )
    session.add(result_obj)
    await session.execute(
        ActiveTest.__table__.delete().where(ActiveTest.id == test.id)
    )
    await session.flush()
    return result_obj
