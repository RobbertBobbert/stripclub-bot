from aiogram import F, Router
from aiogram.types import Message, CallbackQuery
from keyboards.gallery_menu import get_navigation_keyboard
from keyboards.main_menu import get_main_menu
from utils.photo_uploader import get_cached_photos
import os

router = Router()

# Папка для меню
MENU_FOLDER = "photos/menu"

# Хранилище текущих позиций пользователей
user_menu_positions = {}


from aiogram.types import ReplyKeyboardRemove

@router.message(F.text == "📋 Меню")
async def show_menu(message: Message):
    """Показывает меню бара"""
    # Скрываем главное меню (reply-клавиатуру)
    await message.answer("Загрузка...", reply_markup=ReplyKeyboardRemove())
    
    photo_file_ids = await get_cached_photos("menu", MENU_FOLDER, message)

    if not photo_file_ids:
        await message.answer(
            "📋 Меню временно недоступно. Приносим извинения!\n"
            "Скоро мы обновим наше барное меню.",
            reply_markup=get_main_menu()
        )
        return

    user_id = message.from_user.id
    user_menu_positions[user_id] = {
        'index': 0,
        'file_ids': photo_file_ids
    }

    await send_menu_photo(message, user_id, 0)


async def send_menu_photo(message: Message, user_id: int, photo_index: int):
    """Отправляет фото меню с навигацией"""
    user_data = user_menu_positions.get(user_id, {})
    photo_file_ids = user_data.get('file_ids', [])

    if not photo_file_ids or photo_index >= len(photo_file_ids):
        await message.answer("Фото меню временно недоступно.")
        return

    try:
        file_id = photo_file_ids[photo_index]

        caption = f"📋 <b>Наше меню</b> (страница {photo_index + 1} из {len(photo_file_ids)})"

        # Передаём правильный callback_data для возврата
        await message.answer_photo(
            file_id,
            caption=caption,
            reply_markup=get_navigation_keyboard(
                photo_index, 
                len(photo_file_ids), 
                "menu",
                back_callback="back_to_menu"
            )
        )

    except Exception as e:
        print(f"Ошибка отправки фото меню: {e}")
        await message.answer("Ошибка загрузки меню. Попробуйте позже.")


@router.callback_query(F.data.startswith("nav_menu_"))
async def navigate_menu(callback: CallbackQuery):
    """Обработка навигации по меню (карусель)"""
    user_id = callback.from_user.id
    photo_index = int(callback.data.split("_")[2])

    user_data = user_menu_positions.get(user_id, {})
    photo_file_ids = user_data.get('file_ids', [])

    if not photo_file_ids:
        await callback.answer("Меню временно недоступно")
        return

    # Нормализуем индекс (на случай невалидных данных)
    if photo_index < 0:
        photo_index = 0
    if photo_index >= len(photo_file_ids):
        photo_index = len(photo_file_ids) - 1

    # Обновляем позицию пользователя
    user_menu_positions[user_id] = {
        'index': photo_index,
        'file_ids': photo_file_ids
    }

    # Удаляем предыдущее сообщение
    await callback.message.delete()

    # Отправляем новое фото
    await send_menu_photo(callback.message, user_id, photo_index)
    await callback.answer()


@router.callback_query(F.data == "back_to_menu")
async def back_to_main_from_menu(callback: CallbackQuery):
    """Возврат в главное меню из раздела меню"""
    user_id = callback.from_user.id
    if user_id in user_menu_positions:
        del user_menu_positions[user_id]
    
    await callback.message.delete()
    await callback.message.answer(
        "Вы вернулись в главное меню:",
        reply_markup=get_main_menu()
    )
    await callback.answer()