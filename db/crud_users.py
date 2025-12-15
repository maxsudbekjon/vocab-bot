from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import User

async def get_or_create_user(session: AsyncSession, user_id: int, chat_id: int) -> User:
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalars().first()
    if user:
        if user.chat_id != chat_id:
            user.chat_id = chat_id
        return user
    
    user = User(id=user_id, chat_id=chat_id)
    session.add(user)
    await session.flush()
    return user
