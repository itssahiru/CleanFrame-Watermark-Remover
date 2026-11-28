import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
MAX_VIDEO_SECONDS = int(os.getenv("MAX_VIDEO_SECONDS", "120"))

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "नमस्ते! 👋\n\n"
        "मैं **CleanFrame** हूँ — फोटो और शॉर्ट वीडियो (अधिकतम 2 मिनट / 120 सेकंड) "
        "से वॉटरमार्क हटाने का प्रोजेक्ट बॉट।\n\n"
        "अभी मैं **Step 2 (Basic Setup)** में हूँ। जल्द ही हम इमेज और वीडियो क्लीनिंग "
        "पाइपलाइन जोड़ने वाले हैं!"
    )


@dp.message(F.photo)
async def handle_photo(message: types.Message):
    await message.answer("📷 फोटो मिल गई! अगले स्टेप में हम इससे वॉटरमार्क हटाने का प्रोसेस जोड़ेंगे।")


@dp.message(F.video)
async def handle_video(message: types.Message):
    duration = message.video.duration or 0
    if duration > MAX_VIDEO_SECONDS:
        await message.answer(
            f"⚠️ यह वीडियो {duration} सेकंड का है। कृपया अधिकतम {MAX_VIDEO_SECONDS} सेकंड (2 मिनट) तक का शॉर्ट वीडियो भेजें।"
        )
        return

    await message.answer(
        f"🎬 शॉर्ट वीडियो मिल गया ({duration} सेकंड)। अगले स्टेप में हम इसे प्रोसेस करेंगे!"
    )


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
