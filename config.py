from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_GROUP_ID = os.getenv("ADMIN_GROUP_ID")
ADMIN_IDS = [int(id.strip()) for id in os.getenv("ADMIN_IDS", "").split(",") if id.strip()]
# В config.py после загрузки ADMIN_IDS добавьте:
'''print(f"👑 ADMIN_IDS из .env: {os.getenv('ADMIN_IDS')}")
print(f"👑 ADMIN_IDS parsed: {ADMIN_IDS}")'''

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не установлен в .env файле")

'''print(f"✅ BOT_TOKEN загружен: {BOT_TOKEN[:10]}...")
print(f"👑 Администраторы ({len(ADMIN_IDS)}): {ADMIN_IDS}")'''

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

# Данные клуба
CLUB_INFO = {
    "address": "г. Хабаровск, ул. Серышева, 22",
    "phone": "+7‒999‒793‒69‒69",
    "2gis_link": "https://go.2gis.com/tVjgI",
    "social_media": {
        "telegram": "https://t.me/+8e8pbkOVgSdiYjJi"
    }
}