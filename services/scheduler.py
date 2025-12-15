import datetime as dt
from sqlalchemy import select
from db.session import async_session
from db.models import LearningState, User, UserReviewSettings
from apscheduler.schedulers.asyncio import AsyncIOScheduler
async def send_due_reviews(bot):
    now_utc = dt.datetime.utcnow()

    async with async_session() as session:
        settings_result = await session.execute(
            select(UserReviewSettings)
        )
        settings_list = settings_result.scalars().all()

        for settings in settings_list:
            user = await session.get(User, settings.user_id)
            if not user or not user.chat_id:
                continue

            today = dt.date.today()

            due_words = await session.execute(
                select(LearningState).where(
                    LearningState.user_id == user.id,
                    LearningState.next_review_at <= today
                )
            )
            if not due_words.scalars().first():
                continue

            # timezone keyin qo‘shiladi, hozir soddaroq
            current_time = now_utc.strftime("%H:%M")

            if current_time not in settings.review_slots:
                continue

            if settings.last_notified_at:
                if (now_utc - settings.last_notified_at).seconds < 3600:
                    continue

            await bot.send_message(
                user.chat_id,
                "📚 Bugun yodlash vaqti keldi!\n"
                "🧪 Test boshlash tugmasini bosing."
            )

            settings.last_notified_at = now_utc
            await session.commit()


def setup_scheduler(bot):
    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(send_due_reviews, "interval", minutes=1, args=[bot])
    scheduler.start()
