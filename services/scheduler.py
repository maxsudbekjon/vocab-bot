import datetime as dt
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select
from db.session import async_session
from db.models import LearningState, User

async def send_due_reviews(bot):
    now = dt.datetime.utcnow()
    async with async_session() as session:
        result = await session.execute(
            select(LearningState.user_id).where(LearningState.next_review_at <= now)
        )
        user_ids = set(result.scalars().all())
        if not user_ids:
            return

        result = await session.execute(
            select(User).where(User.id.in_(user_ids))
        )
        users = result.scalars().all()

        for u in users:
            try:
                await bot.send_message(
                    u.chat_id,
                    "📆 Bugun takrorlash uchun so'zlaringiz bor. "
                    "Menyudan 🧪 Test boshlash tugmasini bosib takrorlab chiqing."
                )
            except Exception:
                continue

def setup_scheduler(bot) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="UTC")
    # har kuni 1 marta
    scheduler.add_job(send_due_reviews, "cron", hour=5, args=[bot])
    scheduler.start()
    return scheduler
