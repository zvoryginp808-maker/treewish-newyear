import os
import json
import uuid
import threading
from http.server import HTTPServer, SimpleHTTPRequestHandler
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN = "Ваш токен"  # Замените на токен от @BotFather
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MEDIA_DIR = os.path.join(BASE_DIR, "media")
APPROVED_FILE = os.path.join(BASE_DIR, "approved.json")

os.makedirs(MEDIA_DIR, exist_ok=True)


def reset_approved():
    with open(APPROVED_FILE, "w", encoding="utf-8") as f:
        json.dump([], f)


def clear_approved_file():
    if os.path.exists(APPROVED_FILE):
        try:
            os.remove(APPROVED_FILE)
        except OSError:
            pass


reset_approved()


class CORSRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()

    def log_message(self, format, *args):
        if args and "GET /approved.json" in str(args[0]):
            return
        super().log_message(format, *args)


def run_http_server():
    server = HTTPServer(("localhost", 8000), CORSRequestHandler)
    print("HTTP Сервер запущен на http://localhost:8000")
    server.serve_forever()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! 🎄 Отправь мне видеокружок или видео-поздравление, и оно сразу появится на новогодней ёлке!"
    )


async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    file_obj = None

    if message.video_note:
        file_obj = await message.video_note.get_file()
    elif message.video:
        file_obj = await message.video.get_file()

    if file_obj:
        short_id = uuid.uuid4().hex[:10]
        file_name = f"{short_id}.mp4"
        file_path = os.path.join(MEDIA_DIR, file_name)
        await file_obj.download_to_drive(file_path)

        if not os.path.exists(APPROVED_FILE):
            reset_approved()

        with open(APPROVED_FILE, "r+", encoding="utf-8") as f:
            approved = json.load(f)
            if file_name not in approved:
                approved.append(file_name)
                f.seek(0)
                json.dump(approved, f, indent=2)
                f.truncate()

        await message.reply_text("Поздравление принято и уже выводится на ёлку! 🎄")


def main():
    threading.Thread(target=run_http_server, daemon=True).start()

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.VIDEO_NOTE | filters.VIDEO, handle_video))

    print("Telegram бот запущен...")
    try:
        app.run_polling()
    finally:
        clear_approved_file()
        print("Бот остановлен, список одобренных видео очищен.")


if __name__ == "__main__":
    main()