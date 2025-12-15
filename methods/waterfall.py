import datetime as dt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from .base import LearningMethod
from db.models import Word, LearningState

class WaterfallMethod(LearningMethod):
    name = "waterfall"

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
        # oddiy variant: avval eng yangi 20 ta so'zni berish
        sorted_words = sorted(words, key=lambda w: w.created_at, reverse=True)
        return sorted_words[:20]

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

        # oddiy: to'g'ri bo'lsa 14 kunga, xato bo'lsa 3 kunga
        delta = dt.timedelta(days=14 if is_correct else 3)
        today = dt.date.today()
        state.next_review_date = today + dt.timedelta(days=3)
        await session.flush()
