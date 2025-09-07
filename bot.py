import logging
import google.generativeai as genai
import tempfile
import os
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

# ===== CONFIGURASI =====
TELEGRAM_TOKEN = "8478696587:AAFx34nHBMfWDawrQATiaZzXH6BlJbrnWqE"
GEMINI_API_KEY = "AIzaSyC2yHvnrI2PXgpOchTHKuqrbJHLu1vGsZI"

# Konfigurasi Gemini
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-1.5-flash")

# Simpan history tiap user
user_histories = {}

# Logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

def now():
    """Return timestamp string"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ===== HANDLER COMMAND =====
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    user_histories[user_id] = []  # reset history
    username = update.message.from_user.username or update.message.from_user.first_name
    print(f"[{now()}] 🚀 {username} mulai bot dengan /start")
    await update.message.reply_text("Halo! Aku bot Zairnn\nKamu bisa kirim teks, gambar, atau voice note!")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    username = update.message.from_user.username or update.message.from_user.first_name
    print(f"[{now()}] ℹ️ {username} meminta /help")
    await update.message.reply_text("Perintah:\n/start - reset obrolan\n/help - bantuan\n\nKirim teks, gambar, atau voice note 🎙️")

# ===== HANDLER CHAT TEKS =====
async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_message = update.message.text
    user_id = update.message.from_user.id
    username = update.message.from_user.username or update.message.from_user.first_name

    # tampilkan pesan user di terminal
    print(f"[{now()}] 📩 {username}: {user_message}")

    if user_id not in user_histories:
        user_histories[user_id] = []

    user_histories[user_id].append({"role": "user", "parts": [user_message]})

    try:
        response = model.generate_content(user_histories[user_id])
        reply_text = response.text if response.text else "⚠️ Tidak ada jawaban."
        user_histories[user_id].append({"role": "model", "parts": [reply_text]})

        # tampilkan balasan bot di terminal
        print(f"[{now()}] 🤖 Bot: {reply_text}\n{'-'*50}")
        await update.message.reply_text(reply_text)
    except Exception as e:
        print(f"[{now()}] ❌ Error: {e}")
        await update.message.reply_text(f"❌ Error: {e}")

# ===== HANDLER GAMBAR =====
async def handle_image(update: Update, context: ContextTypes.DEFAULT_TYPE):
    username = update.message.from_user.username or update.message.from_user.first_name
    print(f"[{now()}] 🖼️ {username} mengirim gambar")

    photo = update.message.photo[-1]
    file = await photo.get_file()
    img_data = await file.download_as_bytearray()

    await update.message.reply_text("📷 Gambar diterima, lagi diproses...")

    try:
        response = model.generate_content([
            {"role": "user", "parts": [
                "Tolong jelaskan gambar ini",
                {"mime_type": "image/jpeg", "data": img_data}
            ]}
        ])
        reply_text = response.text if response.text else "⚠️ Tidak ada jawaban."

        print(f"[{now()}] 🤖 Bot (gambar): {reply_text}\n{'-'*50}")
        await update.message.reply_text(reply_text)
    except Exception as e:
        print(f"[{now()}] ❌ Error gambar: {e}")
        await update.message.reply_text(f"❌ Error: {e}")

# ===== HANDLER VOICE NOTE =====
async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    username = update.message.from_user.username or update.message.from_user.first_name
    print(f"[{now()}] 🎙️ {username} mengirim voice note")

    user_id = update.message.from_user.id
    voice = await update.message.voice.get_file()

    with tempfile.NamedTemporaryFile(delete=False, suffix=".ogg") as tmp_file:
        await voice.download_to_drive(custom_path=tmp_file.name)
        tmp_path = tmp_file.name

    await update.message.reply_text("🎙️ Voice note diterima, sedang diubah ke teks...")

    try:
        response = model.generate_content([
            {"role": "user", "parts": [
                {"mime_type": "audio/ogg", "data": open(tmp_path, "rb").read()}
            ]}
        ])
        os.remove(tmp_path)

        transcribed_text = response.text if response.text else "(tidak bisa transkrip suara)"
        print(f"[{now()}] 📝 Transkrip {username}: {transcribed_text}")

        await update.message.reply_text(f"📝 Transkrip: {transcribed_text}")

        # Teruskan ke Gemini
        chat_response = model.generate_content(transcribed_text)
        reply_text = chat_response.text if chat_response.text else "⚠️ Tidak ada jawaban."
        print(f"[{now()}] 🤖 Bot (voice): {reply_text}\n{'-'*50}")
        await update.message.reply_text(reply_text)

    except Exception as e:
        print(f"[{now()}] ❌ Error voice: {e}")
        await update.message.reply_text(f"❌ Error saat proses voice: {e}")

# ===== MAIN =====
def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))
    app.add_handler(MessageHandler(filters.PHOTO, handle_image))
    app.add_handler(MessageHandler(filters.VOICE, handle_voice))

    print(f"[{now()}] 🚀 Bot Telegram + Gemini (Text + Image + Voice) sudah jalan...")
    app.run_polling()

if __name__ == "__main__":
    main()
