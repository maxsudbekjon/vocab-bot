import asyncio
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from config import settings
from db.session import init_db
from handlers import start, menu, groups, words, methods, tests, review, study
from services.scheduler import setup_scheduler

async def main():
    await init_db()
    bot = Bot(
    token=settings.bot_token,
    default=DefaultBotProperties(parse_mode="HTML")
)
    dp = Dispatcher(storage=MemoryStorage())

    dp.include_router(start.router)
    dp.include_router(menu.router)
    dp.include_router(groups.router)
    dp.include_router(words.router)
    dp.include_router(methods.router)
    dp.include_router(tests.router)
    dp.include_router(review.router)
    dp.include_router(study.router)

    setup_scheduler(bot)

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
