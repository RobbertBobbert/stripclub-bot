from functools import wraps
from aiogram.types import Message, CallbackQuery
from config import ADMIN_IDS
from config import bot

def admin_required(handler):
    """Декоратор для проверки прав администратора"""
    @wraps(handler)
    async def wrapper(event, *args, **kwargs):
        user_id = None
        if isinstance(event, Message):
            user_id = event.from_user.id
        elif isinstance(event, CallbackQuery):
            user_id = event.from_user.id
        
        # Получаем ID бота
        bot_info = await bot.get_me()
        bot_id = bot_info.id
        
        # Игнорируем запросы от самого бота - ОНИ НЕ НУЖДАЮТСЯ В ПРОВЕРКЕ
        if user_id == bot_id:
            return await handler(event, *args, **kwargs)
        
        if user_id in ADMIN_IDS:
            return await handler(event, *args, **kwargs)
        else:
            if isinstance(event, Message):
                await event.answer("⛔ У вас нет прав администратора!")
            elif isinstance(event, CallbackQuery):
                await event.answer("⛔ У вас нет прав администратора!", show_alert=True)
            return None
    
    return wrapper