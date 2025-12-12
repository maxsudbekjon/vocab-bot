from aiogram import Router, F
from aiogram.types import Message

router = Router()

@router.message(F.text == "/review")
async def review_info(message: Message):
    await message.answer(
        "Haftalik takrorlash uchun scheduler sizga o'zi eslatma yuboradi.\n"
        "Hozircha qo'lda: menyudan 🧪 Test boshlash orqali kerakli guruhni tanlab "
        "takrorlashni amalga oshirishingiz mumkin."
    )
