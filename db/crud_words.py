from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import Word

async def add_word(
    session: AsyncSession,
    owner_id: int,
    group_id: int,
    source: str,
    target: str,
) -> Word:
    w = Word(
        owner_id=owner_id,
        group_id=group_id,
        source_text=source.strip(),
        target_text=target.strip(),
    )
    session.add(w)
    await session.flush()
    return w

async def get_group_words(session: AsyncSession, group_id: int) -> list[Word]:
    result = await session.execute(select(Word).where(Word.group_id == group_id))
    return result.scalars().all()
