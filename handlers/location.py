from aiogram import F, Router
from aiogram.types import Message
from aiogram.enums import ParseMode
from config import CLUB_INFO

router = Router()

@router.message(F.text == "📍 Как нас найти")
async def show_location(message: Message):
    location_text = (
        "🏢 <b>69 Gentlemen's club»</b>\n\n"
        f"📍 <b>Адрес:</b> {CLUB_INFO['address']}\n"
        f"📞 <b>Телефон для связи:</b> {CLUB_INFO['phone']}\n\n"
        f"🗺️ <b>2ГИС:</b> {CLUB_INFO['2gis_link']}\n\n"
        f"📢 <b>наш Telegram:</b> <a href='{CLUB_INFO['social_media']['telegram']}'>Подписаться</a>\n\n"
        "⏰ <b>Время работы:</b> 20:00 - 06:00\n"
        "💵 <b>Средний чек:</b> 10000₽\n\n"
        "Ждем вас в гости! 🎭✨"
    )
    
    await message.answer(location_text, parse_mode=ParseMode.HTML)