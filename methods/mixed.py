import random
from sqlalchemy.ext.asyncio import AsyncSession
from .base import LearningMethod
from db.models import Word
from .spaced_repetition import SpacedRepetitionMethod
from .leitner import LeitnerMethod
from .fixed_interval import FixedIntervalMethod

class MixedMethod(LearningMethod):
    name = "mixed"

    def __init__(self) -> None:
        self.methods = [
            SpacedRepetitionMethod(),
            LeitnerMethod(),
            FixedIntervalMethod(),
        ]

    async def select_words_for_test(
        self,
        user_id: int,
        words: list[Word],
        session: AsyncSession,
    ) -> list[Word]:
        # tasodifiy method bo'yicha tanlaymiz
        m = random.choice(self.methods)
        return await m.select_words_for_test(user_id, words, session)

    async def update_after_answer(
        self,
        user_id: int,
        word: Word,
        is_correct: bool,
        session: AsyncSession,
    ) -> None:
        # hamma methodlar uchun state yangilab ketamiz
        for m in self.methods:
            await m.update_after_answer(user_id, word, is_correct, session)
