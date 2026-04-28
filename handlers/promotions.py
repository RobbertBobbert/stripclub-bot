from aiogram import F, Router
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from keyboards.main_menu import get_main_menu
from utils.photo_uploader import get_cached_photos
import os
from database.promotions_db import promotions_db

router = Router()

# Папка для фото акций
PROMOTIONS_FOLDER = "photos/promotions"

# Хранилище текущих позиций пользователей
user_promotions_positions = {}

from aiogram.types import ReplyKeyboardRemove

@router.message(F.text == "🎁 Акции")
async def show_promotions(message: Message):
    """Показывает акции с навигацией"""
    # Скрываем главное меню (reply-клавиатуру)
    await message.answer("Загрузка...", reply_markup=ReplyKeyboardRemove())
    
    photo_file_ids = await get_cached_photos("promotions", PROMOTIONS_FOLDER, message)

    if not photo_file_ids:
        await message.answer(
            "🎁 Временно акций нет!\n\n"
            "Но мы готовим для вас что-то интересное. "
            "Следите за обновлениями!",
            reply_markup=get_main_menu()
        )
        return

    user_id = message.from_user.id
    user_promotions_positions[user_id] = {
        'index': 0,
        'file_ids': photo_file_ids
    }

    await send_promotion(message, user_id, 0)

async def send_promotion(message: Message, user_id: int, promotion_index: int):
    """Отправляет фото акции с описанием"""
    user_data = user_promotions_positions.get(user_id, {})
    photo_file_ids = user_data.get('file_ids', [])
    
    if not photo_file_ids or promotion_index >= len(photo_file_ids):
        await message.answer("Акции временно недоступны.")
        return
    
    try:
        file_id = photo_file_ids[promotion_index]
        
        # Получаем имя файла по индексу из папки
        folder = "photos/promotions"
        photos = []
        if os.path.exists(folder):
            photos = [f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
            photos.sort()
        
        # Получаем описание по имени файла
        if promotion_index < len(photos):
            photo_name = photos[promotion_index]
            promo_data = promotions_db.get_promotion(photo_name)
        else:
            promo_data = {
                "title": f"🎁 Акция {promotion_index + 1}",
                "description": "Описание временно недоступно"
            }
        
        # Формируем текст для подписи
        caption = (
            f"<b>{promo_data['title']}</b>\n\n"
            f"{promo_data['description']}\n\n"
            f"<i>Акция {promotion_index + 1} из {len(photo_file_ids)}</i>"
        )
        
        # Создаем кнопки навигации
        keyboard = get_promotion_keyboard(promotion_index, len(photo_file_ids))
        
        await message.answer_photo(
            file_id,
            caption=caption,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
    except Exception as e:
        print(f"Ошибка отправки акции: {e}")
        await message.answer("Ошибка загрузки акции. Попробуйте позже.")

def get_promotion_keyboard(current_index: int, total_photos: int) -> InlineKeyboardMarkup:
    """Создает клавиатуру для навигации по акциям (карусель)"""
    # Вычисляем индексы для зацикленной навигации
    prev_index = current_index - 1 if current_index > 0 else total_photos - 1
    next_index = current_index + 1 if current_index < total_photos - 1 else 0
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="◀ Назад", callback_data=f"nav_promo_{prev_index}"),
            InlineKeyboardButton(text=f"{current_index + 1}/{total_photos}", callback_data="count"),
            InlineKeyboardButton(text="Вперед ▶", callback_data=f"nav_promo_{next_index}")
        ],
        [InlineKeyboardButton(text="🔙 В главное меню", callback_data="back_to_main_from_promo")]
    ])
    
    return keyboard

@router.callback_query(F.data.startswith("nav_promo_"))
async def navigate_promotion(callback: CallbackQuery):
    """Обработка навигации по акциям (карусель)"""
    user_id = callback.from_user.id
    promotion_index = int(callback.data.split("_")[2])
    
    user_data = user_promotions_positions.get(user_id, {})
    photo_file_ids = user_data.get('file_ids', [])
    
    # Проверка на всякий случай (хотя индексы теперь всегда корректны)
    if not photo_file_ids:
        await callback.answer("Акции недоступны")
        return
    
    # Нормализуем индекс (на случай, если придёт невалидный)
    if promotion_index < 0:
        promotion_index = 0
    if promotion_index >= len(photo_file_ids):
        promotion_index = len(photo_file_ids) - 1
    
    # Обновляем позицию пользователя
    user_promotions_positions[user_id] = {
        'index': promotion_index,
        'file_ids': photo_file_ids
    }
    
    # Удаляем предыдущее сообщение
    await callback.message.delete()
    
    # Отправляем новую акцию
    await send_promotion(callback.message, user_id, promotion_index)
    await callback.answer()

@router.callback_query(F.data == "back_to_main_from_promo")
async def back_to_main_from_promo(callback: CallbackQuery):
    """Возврат в главное меню из раздела акций"""
    user_id = callback.from_user.id
    if user_id in user_promotions_positions:
        del user_promotions_positions[user_id]
    
    await callback.message.delete()
    await callback.message.answer(
        "Вы вернулись в главное меню:",
        reply_markup=get_main_menu()
    )
    await callback.answer()