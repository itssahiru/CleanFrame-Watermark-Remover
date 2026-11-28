import asyncio
import logging
import os
import subprocess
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


def clean_video_test(input_path: str, silent_output: str, final_output: str) -> None:
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        raise RuntimeError("इनपुट वीडियो नहीं खुल सका।")

    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    # टेस्टिंग के लिए निचले हिस्से में वॉटरमार्क मास्क (ज़रूरत अनुसार कोऑर्डिनेट्स बदलें)
    mask = np.zeros((height, width), dtype=np.uint8)
    y1 = int(height * 0.85)
    y2 = int(height * 0.98)
    x1 = int(width * 0.15)
    x2 = int(width * 0.85)
    mask[y1:y2, x1:x2] = 255

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(silent_output, fourcc, fps, (width, height))

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        cleaned = cv2.inpaint(frame, mask, 3, cv2.INPAINT_TELEA)
        out.write(cleaned)

    cap.release()
    out.release()

    # ओरिजिनल वीडियो का ऑडियो और क्लीन वीडियो को मर्ज करना (यदि ffmpeg उपलब्ध हो)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        silent_output,
        "-i",
        input_path,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0?",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-c:a",
        "aac",
        final_output,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        # यदि ffmpeg फेल हो तो कम से कम प्रोसेस्ड वीडियो भेज दें
        os.replace(silent_output, final_output)


@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "नमस्ते! 👋\n\n"
        "CleanFrame टेस्ट मोड तैयार है।\n"
        "एक शॉर्ट वीडियो (अधिकतम 120 सेकंड) भेजें ताकि अपलोड, प्रोसेसिंग और रिटर्न चेक हो सके।"
    )


@dp.message(F.video)
async def handle_video(message: types.Message):
    duration = message.video.duration or 0
    if duration > MAX_VIDEO_SECONDS:
        await message.answer(
            f"⚠️ यह वीडियो {duration} सेकंड का है। कृपया {MAX_VIDEO_SECONDS} सेकंड तक का वीडियो भेजें।"
        )
        return

    msg = await message.answer("📥 वीडियो डाउनलोड और प्रोसेस हो रहा है...")

    with tempfile.TemporaryDirectory() as tmpdir:
        in_path = os.path.join(tmpdir, "input.mp4")
        silent_path = os.path.join(tmpdir, "silent.mp4")
        final_path = os.path.join(tmpdir, "output.mp4")

        tg_file = await bot.get_file(message.video.file_id)
        await bot.download_file(tg_file.file_path, destination=in_path)

        await asyncio.to_thread(clean_video_test, in_path, silent_path, final_path)
