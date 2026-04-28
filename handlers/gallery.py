from aiogram import F, Router
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from keyboards.gallery_menu import get_gallery_menu, get_navigation_keyboard
from keyboards.main_menu import get_main_menu
from utils.photo_uploader import get_cached_photos
import os

router = Router()

# Папки для фото
PHOTO_FOLDERS = {
    "club": "photos/club",
    "girls": "photos/girls"
}

# Хранилище текущих позиций пользователей
user_gallery_positions = {}


@router.message(F.text == "📸 Галерея")
async def show_gallery(message: Message):
    gallery_text = (
        "📸 <b>Галерея</b>\n\n"
        "Выберите раздел для просмотра:\n"
        "• 🏢 Наш клуб - фото интерьеров и атмосферы\n"
        "• 💃 Девочки - наши прекрасные танцовщицы"
    )
    await message.answer(gallery_text, reply_markup=get_gallery_menu())


@router.message(F.text == "🏢 Наш клуб")
async def show_club_photos(message: Message, state: FSMContext):
    await show_photo_category(message, "club", "Наши уютные интерьеры и атмосфера клуба 🏢")


@router.message(F.text == "💃 Девочки")
async def show_girls_photos(message: Message, state: FSMContext):
    await show_photo_category(message, "girls", "Наши прекрасные танцовщицы 💃")


from aiogram.types import ReplyKeyboardRemove

async def show_photo_category(message: Message, category: str, description: str):
    """Показывает фото категории с навигацией"""
    # Скрываем главное меню (reply-клавиатуру)
    await message.answer("Загрузка...", reply_markup=ReplyKeyboardRemove())
    
    folder_path = PHOTO_FOLDERS[category]
    photo_file_ids = await get_cached_photos(category, folder_path, message)

    if not photo_file_ids:
        await message.answer(
            f"📸 В разделе пока нет фотографий.\n\n"
            f"Скоро мы добавим {description.lower()}!",
            reply_markup=get_gallery_menu()
        )
        return

    user_id = message.from_user.id
    user_gallery_positions[user_id] = {
        'category': category,
        'index': 0,
        'file_ids': photo_file_ids
    }

    await send_category_photo(message, user_id, category, 0)


async def send_category_photo(message: Message, user_id: int, category: str, photo_index: int):
    """Отправляет фото категории с навигацией"""
    user_data = user_gallery_positions.get(user_id, {})
    photo_file_ids = user_data.get('file_ids', [])

    if not photo_file_ids or photo_index >= len(photo_file_ids):
        await message.answer("Фотографии временно недоступны.")
        return

    try:
        file_id = photo_file_ids[photo_index]

        captions = {
            "club": f"🏢 <b>Наш клуб</b> (фото {photo_index + 1} из {len(photo_file_ids)})",
            "girls": f"💃 <b>Наши танцовщицы</b> (фото {photo_index + 1} из {len(photo_file_ids)})"
        }

        caption = captions.get(category, f"Фото {photo_index + 1} из {len(photo_file_ids)}")

        # Отправляем фото по file_id - это мгновенно!
        await message.answer_photo(
            file_id,
            caption=caption,
            reply_markup=get_navigation_keyboard(photo_index, len(photo_file_ids), category)
        )

    except Exception as e:
        print(f"Ошибка отправки фото {category}: {e}")
        await message.answer("Ошибка загрузки фото. Попробуйте позже.")


@router.callback_query(F.data.startswith("nav_club_") | F.data.startswith("nav_girls_"))
async def navigate_gallery(callback: CallbackQuery):
    """Обработка навигации по галерее"""
    user_id = callback.from_user.id
    data_parts = callback.data.split("_")
    category = data_parts[1]
    photo_index = int(data_parts[2])

    user_data = user_gallery_positions.get(user_id, {})
    photo_file_ids = user_data.get('file_ids', [])

    if not photo_file_ids or photo_index >= len(photo_file_ids):
        await callback.answer("Достигнут конец галереи")
        return

    # Обновляем позицию пользователя
    user_gallery_positions[user_id] = {
        'category': category,
        'index': photo_index,
        'file_ids': photo_file_ids
    }

    # Удаляем предыдущее сообщение
    await callback.message.delete()

    # Отправляем новое фото
    await send_category_photo(callback.message, user_id, category, photo_index)
    await callback.answer()


@router.callback_query(F.data == "back_to_gallery")
async def back_to_gallery_menu(callback: CallbackQuery):
    """Возврат в меню галереи из просмотра фото"""
    user_id = callback.from_user.id
    if user_id in user_gallery_positions:
        del user_gallery_positions[user_id]

    await callback.message.delete()
    await callback.message.answer(
        "📸 Выберите раздел галереи:",
        reply_markup=get_gallery_menu()
    )
    await callback.answer()


@router.message(F.text == "⬅️ Назад")
async def back_to_main(message: Message):
    """Возврат в главное меню из меню галереи"""
    await message.answer("Главное меню:", reply_markup=get_main_menu())