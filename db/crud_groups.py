from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import Group
from services.code_generator import generate_group_code

async def create_group(session: AsyncSession, owner_id: int, title: str) -> Group:
    code = generate_group_code()
    group = Group(owner_id=owner_id, title=title, code=code)
    session.add(group)
    await session.flush()
    return group

async def get_user_groups(session: AsyncSession, owner_id: int) -> list[Group]:
    result = await session.execute(select(Group).where(Group.owner_id == owner_id))
    return result.scalars().all()

async def get_group_by_code(session: AsyncSession, code: str) -> Group | None:
    result = await session.execute(select(Group).where(Group.code == code))
    return result.scalars().first()

async def get_group_by_id(session: AsyncSession, group_id: int) -> Group | None:
    return await session.get(Group, group_id)
