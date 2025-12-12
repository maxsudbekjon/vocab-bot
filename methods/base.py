from abc import ABC, abstractmethod
from typing import Sequence
from sqlalchemy.ext.asyncio import AsyncSession
from db.models import Word

class LearningMethod(ABC):
    name: str

    @abstractmethod
    async def select_words_for_test(
        self,
        user_id: int,
        words: Sequence[Word],
        session: AsyncSession,
    ) -> list[Word]:
        ...

    @abstractmethod
    async def update_after_answer(
        self,
        user_id: int,
        word: Word,
        is_correct: bool,
        session: AsyncSession,
    ) -> None:
        ...
