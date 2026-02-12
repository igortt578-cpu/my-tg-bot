import asyncio
import sqlite3
import os
from flask import Flask
from threading import Thread
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from apscheduler.schedulers.asyncio import AsyncIOScheduler

# --- НАСТРОЙКИ ---
# Твой токен уже здесь
TOKEN = "8299179957:AAGjmM7qkSXdKB9LldyOfbbl2VlEuJ3OzD0"

# ВНИМАНИЕ: Замени это число на ID твоего чата! 
# Его можно узнать через @userinfobot (перешли ему сообщение из чата)
CHAT_ID = -100123456789 

bot = Bot(token=TOKEN)
dp = Dispatcher()
scheduler = AsyncIOScheduler(timezone="Europe/Moscow")
app = Flask('')

# База данных для хранения активности
db = sqlite3.connect("activity.db", check_same_thread=False)
cur = db.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY, 
    name TEXT, 
    msgs INTEGER DEFAULT 0
)""")
db.commit()

# Веб-сервер для Render (чтобы сервис не засыпал)
@app.route('/')
def home(): 
    return "Бот активен и работает!"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

# Функция отправки приветствий по расписанию
async def send_greet(text):
    try:
        await bot.send_message(CHAT_ID, text)
    except Exception as e:
        print(f"Ошибка при отправке рассылки: {e}")

# Команда ТОП АКТ
@dp.message(Command("топ_акт"))
async def get_top(message: types.Message):
    cur.execute("SELECT name, msgs FROM users ORDER BY msgs DESC LIMIT 10")
    res = cur.fetchall()
    
    if not res:
        await message.answer("Статистика пока пуста. Начните общаться!")
        return
        
    text = "🏆 **ТОП АКТИВИСТОВ ЧАТА:**\n\n"
    for i, row in enumerate(res, 1):
        text += f"{i}. {row[0]} — {row[1]} сообщ.\n"
    
    await message.answer(text, parse_mode="Markdown")

# Подсчет сообщений
@dp.message()
async def count_messages(msg: types.Message):
    # Не считаем ботов и системные сообщения
    if msg.from_user and not msg.from_user.is_bot:
        user_id = msg.from_user.id
        user_name = msg.from_user.full_name
        
        cur.execute("INSERT OR IGNORE INTO users (id, name) VALUES (?, ?)", (user_id, user_name))
        cur.execute("UPDATE users SET msgs = msgs + 1 WHERE id = ?", (user_id,))
        db.commit()

async def main():
    # Запуск веб-сервера в фоновом потоке
    Thread(target=run_web).start()
    
    # Настройка расписания (8:00 и 22:00 по МСК)
    scheduler.add_job(send_greet, "cron", hour=8, minute=
