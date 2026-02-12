import asyncio
import sqlite3
import os
from flask import Flask
from threading import Thread
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler

# --- НАСТРОЙКИ (ВСТАВЬ СВОИ) ---
TOKEN = "8299179957:AAGjmM7qkSXdKB9LldyOfbbl2VlEuJ3OzD0"
CHAT_ID = -100123456789  # ID твоего чата (с минусом)

bot = Bot(token=TOKEN)
dp = Dispatcher()
scheduler = AsyncIOScheduler(timezone="Europe/Moscow")
app = Flask('')

# --- БАЗА ДАННЫХ ---
db = sqlite3.connect("activity.db", check_same_thread=False)
cur = db.cursor()
cur.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, msgs INTEGER DEFAULT 0)")
db.commit()

# --- ВЕБ-СЕРВЕР ДЛЯ RENDER (ЧТОБЫ НЕ СПАЛ) ---
@app.route('/')
def home(): return "Бот работает!"

def run():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

# --- ЛОГИКА БОТА ---
async def send_greet(text):
    try: await bot.send_message(CHAT_ID, text)
    except: pass

@dp.message(Command("топ_акт"))
async def get_top(message: types.Message):
    cur.execute("SELECT name, msgs FROM users ORDER BY msgs DESC LIMIT 10")
    res = cur.fetchall()
    if not res:
        await message.answer("Статистики пока нет.")
        return
    text = "🏆 **ТОП АКТИВИСТОВ:**\n\n"
    for i, row in enumerate(res, 1):
        text += f"{i}. {row[0]} — {row[1]} сообщ.\n"
    await message.answer(text, parse_mode="Markdown")

@dp.message()
async def count(message: types.Message):
    if not message.from_user or message.from_user.is_bot: return
    cur.execute("INSERT OR IGNORE INTO users (id, name) VALUES (?, ?)", 
                (message.from_user.id, message.from_user.full_name))
    cur.execute("UPDATE users SET msgs = msgs + 1 WHERE id = ?", (message.from_user.id,))
    db.commit()

async def main_logic():
    # Запуск веб-сервера в отдельном потоке
    Thread(target=run).start()
    
    # Настройка утреннего и вечернего сообщения
    scheduler.add_job(send_greet, "cron", hour=8, minute=0, args=["☀️ Доброе утро!"])
    scheduler.add_job(send_greet, "cron", hour=22, minute=0, args=["🌙 Доброй ночи!"])
    scheduler.start()
    
    # Запуск бота
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main_logic())
