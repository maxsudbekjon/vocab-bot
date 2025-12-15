import datetime as dt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from .base import LearningMethod
from db.models import Word, LearningState

class LeitnerMethod(LearningMethod):
    name = "leitner"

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
            if state is None:
                due.append(w)
            else:
                # box -> interval
                box = state.box or 1
                days = {1: 1, 2: 3, 3: 7, 4: 14, 5: 30}.get(box, 30)
                if state.next_review_at <= now:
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
                box=1,
            )
            session.add(state)
            await session.flush()

        if is_correct:
            state.box = min((state.box or 1) + 1, 5)
        else:
            state.box = 1

        days = {1: 1, 2: 3, 3: 7, 4: 14, 5: 30}.get(state.box or 1, 30)
        today = dt.date.today()
        state.next_review_date = today + dt.timedelta(days=3)
        await session.flush()
