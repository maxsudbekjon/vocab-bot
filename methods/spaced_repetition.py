import datetime as dt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from .base import LearningMethod
from db.models import Word, LearningState

class SpacedRepetitionMethod(LearningMethod):
    name = "spaced_repetition"

    async def _get_state(
        self, user_id: int, word_id: int, session: AsyncSession
    ) -> LearningState | None:
        result = await session.execute(
            select(LearningState).where(
                LearningState.user_id == user_id,
                LearningState.word_id == word_id,
                LearningState.method == self.name,
            )
        )
        return result.scalars().first()

    async def select_words_for_test(
        self,
        user_id: int,
        words: list[Word],
        session: AsyncSession,
    ) -> list[Word]:
        now = dt.datetime.utcnow()
        due: list[Word] = []

        for w in words:
            state = await self._get_state(user_id, w.id, session)
            if state is None or state.next_review_at <= now:
                due.append(w)

        return due[:20]

    async def update_after_answer(
        self,
        user_id: int,
        word: Word,
        is_correct: bool,
        session: AsyncSession,
    ) -> None:
        now = dt.datetime.utcnow()
        state = await self._get_state(user_id, word.id, session)
        if state is None:
            state = LearningState(
                user_id=user_id,
                word_id=word.id,
                method=self.name,
                next_review_at=now,
                correct_in_row=0,
            )
            session.add(state)
            await session.flush()

        if is_correct:
            state.correct_in_row += 1
            if state.correct_in_row == 1:
                delta = dt.timedelta(days=3)
            elif state.correct_in_row == 2:
                delta = dt.timedelta(days=7)
            else:
                delta = dt.timedelta(days=30)
        else:
            state.correct_in_row = 0
            delta = dt.timedelta(days=7)

        today = dt.date.today()
        state.next_review_date = today + dt.timedelta(days=3)
        await session.flush()
