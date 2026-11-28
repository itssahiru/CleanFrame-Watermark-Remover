import asyncio
import logging
import os
import tempfile
import cv2
import numpy as np
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from aiogram.types import FSInputFile
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
MAX_VIDEO_SECONDS = int(os.getenv("MAX_VIDEO_SECONDS", "120"))

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def fast_clean_video(input_path: str, output_path: str) -> None:
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        raise RuntimeError("वीडियो फाइल नहीं खुल सकी।")

    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    # स्पीड के लिए अधिकतम चौड़ाई 720px तक सीमित रखें
    out_w, out_h = width, height
    if width > 720:
        ratio = 720 / width
        out_w = 720
        out_h = max(2, int(height * ratio))
        out_w -= out_w % 2
        out_h -= out_h % 2

    # ऊपरी और निचले कोनों/पट्टियों के संभावित वॉटरमार्क क्षेत्र के लिए मास्क
    mask = np.zeros((out_h, out_w), dtype=np.uint8)
    mask[int(out_h * 0.86) : int(out_h * 0.98), int(out_w * 0.10) : int(out_w * 0.90)] = 255
    mask[int(out_h * 0.02) : int(out_h * 0.12), int(out_w * 0.05) : int(out_w * 0.55)] = 255

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(output_path, fourcc, fps, (out_w, out_h))

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if (out_w, out_h) != (width, height):
            frame = cv2.resize(frame, (out_w, out_h), interpolation=cv2.INTER_AREA)
        cleaned = cv2.inpaint(frame, mask, 2, cv2.INPAINT_TELEA)
        out.write(cleaned)

    cap.release()
    out.release()


@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "⚡ CleanFrame फास्ट मोड चालू है!\n"
        "120 सेकंड तक का शॉर्ट वीडियो भेजें — वॉटरमार्क हटाकर तुरंत वापस भेजा जाएगा।"
    )


@dp.message(F.video)
async def handle_video(message: types.Message):
    duration = message.video.duration or 0
    if duration > MAX_VIDEO_SECONDS:
        await message.answer(f"⚠️ कृपया {MAX_VIDEO_SECONDS} सेकंड तक का वीडियो भेजें।")
        return

    wait_msg = await message.answer("⚡ वीडियो तेज़ी से क्लीन हो रहा है...")

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            in_file = os.path.join(tmpdir, "in.mp4")
            out_file = os.path.join(tmpdir, "out.mp4")

            tg_file = await bot.get_file(message.video.file_id)
            await bot.download_file(tg_file.file_path, destination=in_file)

            await asyncio.to_thread(fast_clean_video, in_file, out_file)

            await message.answer_video(
                video=FSInputFile(out_file),
                caption="✅ वॉटरमार्क क्लीन करके वीडियो भेज दिया गया है!",
            )
    except Exception as e:
        logging.exception("Error: %s", e)
        await message.answer("❌ वीडियो प्रोसेस करने में दिक्कत आई, कृपया दोबारा भेजें।")
    finally:
        try:
            await wait_msg.delete()
        except Exception:
            pass


async def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN सेट नहीं है।")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
