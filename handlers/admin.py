"""
Админ-панель для управления ботом
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, BufferedInputFile, FSInputFile
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from datetime import datetime
from utils.admin_decorator import admin_required
from database.photo_db import photo_db
from database.promotions_db import promotions_db
from database.users_db import users_db
import os
import pandas as pd
from io import BytesIO

router = Router()

# ==================== СОСТОЯНИЯ ДЛЯ FSM ====================

class AdminStates(StatesGroup):
    """Состояния для FSM в админ-панели"""
    waiting_for_photo = State()          # Ожидание загрузки фото
    waiting_for_promo_edit = State()     # Ожидание редактирования акции


# ==================== КОНФИГУРАЦИЯ КАТЕГОРИЙ ====================

CATEGORIES = {
    "club": {
        "name": "Наш клуб",
        "folder": "photos/club",
        "section": "gallery",
        "emoji": "🏢",
        "has_description": False
    },
    "girls": {
        "name": "Девочки",
        "folder": "photos/girls",
        "section": "gallery",
        "emoji": "💃",
        "has_description": False
    },
    "menu": {
        "name": "Меню",
        "folder": "photos/menu",
        "section": "menu",
        "emoji": "📋",
        "has_description": False
    },
    "promotions": {
        "name": "Акции",
        "folder": "photos/promotions",
        "section": "promotions",
        "emoji": "🎁",
        "has_description": True   # У акций есть описания
    }
}


# ==================== ГЛАВНАЯ ПАНЕЛЬ ====================

@router.message(Command("admin"))
@admin_required
async def admin_panel(message: Message):
    """
    Главная панель администратора.
    Показывает общую статистику и доступные разделы управления.
    """
    users_count = users_db.get_users_count()
    users_with_contacts = len(users_db.get_users_with_contacts())
    
    # Количество закешированных фото
    cached_stats = {
        cat: len(photo_db.get_photos(cat)) for cat in CATEGORIES.keys()
    }
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📸 Управление галереей", callback_data="admin_section_gallery")],
        [InlineKeyboardButton(text="📋 Управление меню", callback_data="admin_section_menu")],
        [InlineKeyboardButton(text="🎁 Управление акциями", callback_data="admin_section_promotions")],
        [InlineKeyboardButton(text="✉️ Рассылка", callback_data="admin_mailing")],
        [InlineKeyboardButton(text="👥 Пользователи", callback_data="admin_user_stats")],
        [InlineKeyboardButton(text="🔄 Очистить кеш", callback_data="admin_clear_cache_menu")],
        [InlineKeyboardButton(text="📊 Общая статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="🔙 Закрыть", callback_data="admin_close")]
    ])
    
    text = (
        "👑 <b>Панель администратора</b>\n\n"
        f"👥 Пользователей: <b>{users_count}</b>\n"
        f"📞 С контактами: <b>{users_with_contacts}</b>\n\n"
        f"💾 Закешировано фото:\n"
    )
    
    for cat_key, cat_info in CATEGORIES.items():
        text += f"• {cat_info['emoji']} {cat_info['name']}: {cached_stats[cat_key]}\n"
    
    text += "\nВыберите раздел для управления:"
    
    await message.answer(text, parse_mode="HTML", reply_markup=keyboard)


@router.message(Command("cancel_admin"))
@admin_required
async def cancel_admin_state(message: Message, state: FSMContext):
    """
    Отмена текущего админского действия (редактирование акции, добавление фото, рассылка и т.д.)
    """
    current_state = await state.get_state()
    
    # Отмена редактирования акции
    if current_state == AdminStates.waiting_for_promo_edit:
        await state.clear()
        await message.answer(
            "❌ Редактирование описания отменено.\n"
            "Возвращаю к просмотру фото...",
            parse_mode="HTML"
        )
        data = await state.get_data()
        category_key = data.get("editing_category", "promotions")
        
        # Получаем file_ids из кеша
        file_ids = photo_db.get_photos(category_key)
        
        if file_ids:
            # Берём индекс из данных или 0
            index = data.get("editing_photo_index", 0)
            if index >= len(file_ids):
                index = 0
            await send_photo_preview(message, message.from_user.id, category_key, file_ids, index)
        else:
            # Если кеша нет, показываем меню категории
            await admin_show_category_menu(message, category_key)
        return
        
    # Отмена добавления фото
    if current_state == AdminStates.waiting_for_photo:
        await state.clear()
        await message.answer(
            "❌ Добавление фото отменено.\n"
            "Возвращаю в админ-панель...",
            parse_mode="HTML"
        )
        await admin_panel(message)
        return
    
    # Отмена создания рассылки
    from handlers.admin_mailing import MailingStates, show_mailing_menu

    if current_state in [MailingStates.waiting_for_content, MailingStates.waiting_for_text, MailingStates.waiting_for_confirmation]:
        await state.clear()
        await message.answer("❌ Создание рассылки отменено. Возвращаю в меню рассылок...")
        await show_mailing_menu(message)
        return
    
    await message.answer("Нет активных админских действий для отмены.")

# ==================== РАЗДЕЛЫ МЕНЮ ====================

@router.callback_query(F.data.startswith("admin_section_"))
@admin_required
async def admin_section(callback: CallbackQuery):
    """
    Показывает список категорий в выбранном разделе.
    Если в разделе только одна категория - сразу переходит к ней.
    """
    section = callback.data.split("_")[2]  # gallery, menu, promotions
    
    # Фильтруем категории по секции
    categories_in_section = {
        cat_key: cat_info for cat_key, cat_info in CATEGORIES.items()
        if cat_info["section"] == section
    }
    
    ## Если в разделе только одна категория - сразу переходим к ней
    if len(categories_in_section) == 1:
        cat_key = list(categories_in_section.keys())[0]
        # Удаляем текущее сообщение с выбором раздела
        await callback.message.delete()
        # Отправляем новое сообщение с управлением категорией
        await admin_show_category_menu(callback.message, cat_key)
        return
        
    # Если несколько категорий - показываем выбор
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    for cat_key, cat_info in categories_in_section.items():
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(
                text=f"{cat_info['emoji']} {cat_info['name']}",
                callback_data=f"admin_back_to_category_{cat_key}"
            )
        ])
    
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back")
    ])
    
    section_names = {
        "gallery": "Галерея",
        "menu": "Меню",
        "promotions": "Акции"
    }
    
    await callback.message.edit_text(
        f"📁 <b>Управление разделом '{section_names.get(section, section)}'</b>\n\n"
        "Выберите категорию:",
        parse_mode="HTML",
        reply_markup=keyboard
    )
    await callback.answer()



async def show_admin_panel_edit(message: Message):
    """Показывает главную админ-панель (редактирует текущее сообщение)"""
    users_count = users_db.get_users_count()
    users_with_contacts = len(users_db.get_users_with_contacts())
    
    cached_stats = {
        cat: len(photo_db.get_photos(cat)) for cat in CATEGORIES.keys()
    }
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📸 Управление галереей", callback_data="admin_section_gallery")],
        [InlineKeyboardButton(text="📋 Управление меню", callback_data="admin_section_menu")],
        [InlineKeyboardButton(text="🎁 Управление акциями", callback_data="admin_section_promotions")],
        [InlineKeyboardButton(text="✉️ Рассылка", callback_data="admin_mailing")],
        [InlineKeyboardButton(text="👥 Пользователи", callback_data="admin_user_stats")],
        [InlineKeyboardButton(text="🔄 Очистить кеш", callback_data="admin_clear_cache_menu")],
        [InlineKeyboardButton(text="📊 Общая статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="🔙 Закрыть", callback_data="admin_close")]
    ])
    
    text = (
        "👑 <b>Панель администратора</b>\n\n"
        f"👥 Пользователей: <b>{users_count}</b>\n"
        f"📞 С контактами: <b>{users_with_contacts}</b>\n\n"
        f"💾 Закешировано фото:\n"
    )
    
    for cat_key, cat_info in CATEGORIES.items():
        text += f"• {cat_info['emoji']} {cat_info['name']}: {cached_stats[cat_key]}\n"
    
    text += "\nВыберите раздел для управления:"
    
    try:
        await message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
    except:
        await message.answer(text, parse_mode="HTML", reply_markup=keyboard)

# ==================== УПРАВЛЕНИЕ КАТЕГОРИЕЙ ====================

async def admin_show_category_menu(message: Message, category_key: str):
    """Показывает меню управления категорией новым сообщением"""
    cat_info = CATEGORIES.get(category_key)
    
    if not cat_info:
        await message.answer("Неизвестная категория!")
        return
    
    folder = cat_info["folder"]
    os.makedirs(folder, exist_ok=True)
    
    photos = []
    if os.path.exists(folder):
        photos = [f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
        photos.sort()
    
    cached_count = len(photo_db.get_photos(category_key))
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Добавить фото", callback_data=f"admin_add_{category_key}")],
        [InlineKeyboardButton(text="👁️ Просмотреть фото", callback_data=f"admin_view_{category_key}")],
        [InlineKeyboardButton(text="🔄 Очистить кеш", callback_data=f"admin_cache_{category_key}")]
    ])
    
    section_categories = [k for k, v in CATEGORIES.items() if v["section"] == cat_info["section"]]
    if len(section_categories) == 1:
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back")
        ])
    else:
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(text="⬅️ Назад", callback_data=f"admin_section_{cat_info['section']}")
        ])
    
    photos_list = ""
    if photos:
        photos_list = f"\n📷 <b>Фото ({len(photos)} шт.):</b>\n"
        for i, photo in enumerate(photos[:10], 1):
            photos_list += f"{i}. {photo}\n"
        if len(photos) > 10:
            photos_list += f"... и еще {len(photos) - 10}\n"
    else:
        photos_list = "\n📷 <b>Фото пока нет</b>\n"
    
    text = (
        f"{cat_info['emoji']} <b>{cat_info['name']}</b>\n\n"
        f"📁 Папка: {folder}\n"
        f"📷 Фото: {len(photos)} шт.\n"
        f"💾 В кеше: {cached_count} шт.\n"
        f"{photos_list}\n"
        f"<i>• Добавить фото - загрузить новое\n"
        f"• Просмотреть фото - листать галерею\n"
        f"• Очистить кеш - перезагрузить фото</i>"
    )
    
    await message.answer(text, parse_mode="HTML", reply_markup=keyboard)

# ==================== ДОБАВЛЕНИЕ ФОТО ====================

@router.callback_query(F.data.startswith("admin_add_"))
@admin_required
async def admin_add_photo_start(callback: CallbackQuery, state: FSMContext):
    """
    Начало процесса добавления фото.
    Запрашивает у админа отправку фото.
    """
    category_key = callback.data.split("_")[2]
    cat_info = CATEGORIES.get(category_key)
    
    if not cat_info:
        await callback.answer("Неизвестная категория!")
        return
    
    await state.update_data(target_category=category_key, target_folder=cat_info["folder"])
    
    await callback.message.edit_text(
        f"📸 <b>Добавление фото в '{cat_info['name']}'</b>\n\n"
        f"Отправьте фото в этот чат.\n\n"
        f"Поддерживаются форматы: JPG, PNG, WEBP\n\n"
        f"<i>Для отмены отправьте /cancel_admin</i>",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_for_photo)
    await callback.answer()


@router.message(AdminStates.waiting_for_photo)
@admin_required
async def handle_photo_upload(message: Message, state: FSMContext):
    """
    Обработка загруженного фото.
    Сохраняет фото в нужную папку и сразу кеширует.
    """
    data = await state.get_data()
    category_key = data.get("target_category")
    folder = data.get("target_folder")
    
    if not message.photo:
        await message.answer("❌ Пожалуйста, отправьте фото (не документ)")
        return
    
    os.makedirs(folder, exist_ok=True)
    
    # Вычисляем номер следующего фото
    existing_files = os.listdir(folder)
    photo_files = [f for f in existing_files if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
    next_number = len(photo_files) + 1
    filename = f"{next_number:02d}.jpg"
    file_path = os.path.join(folder, filename)
    
    # Скачиваем фото
    photo = message.photo[-1]
    file = await message.bot.get_file(photo.file_id)
    await message.bot.download_file(file.file_path, file_path)
    
    # === НОВЫЙ КОД: КЕШИРУЕМ ФОТО СРАЗУ ===
    from utils.photo_uploader import cache_single_photo
    await cache_single_photo(category_key, file_path, message)
    # ====================================
    
    # НЕ ОЧИЩАЕМ КЕШ, потому что мы его только что заполнили
    # photo_db.clear_category(category_key)  # <-- УДАЛИ ЭТУ СТРОКУ
    
    cat_info = CATEGORIES.get(category_key, {})
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Вернуться к управлению", callback_data=f"admin_back_to_category_{category_key}")],
        [InlineKeyboardButton(text="🏠 В главное меню", callback_data="admin_back")]
    ])
    
    await message.answer(
        f"✅ Фото добавлено в '{cat_info.get('name', category_key)}'\n"
        f"📁 Имя файла: {filename}\n\n"
        f"Фото сразу закешировано и готово к просмотру!",
        reply_markup=keyboard
    )
    await state.clear()


# ==================== УДАЛЕНИЕ ФОТО ====================

@router.callback_query(F.data.startswith("admin_remove_"))
@admin_required
async def admin_remove_photo_menu(callback: CallbackQuery):
    """
    Показывает список фото для удаления.
    """
    category_key = callback.data.split("_")[2]
    cat_info = CATEGORIES.get(category_key)
    
    if not cat_info:
        await callback.answer("Неизвестная категория!")
        return
    
    folder = cat_info["folder"]
    photos = []
    if os.path.exists(folder):
        photos = [f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
        photos.sort()
    
    if not photos:
        await callback.answer("Нет фото для удаления!", show_alert=True)
        return
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    for i, photo in enumerate(photos):
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(text=f"🗑️ {photo}", callback_data=f"admin_delete_{category_key}_{i}")
        ])
    
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="⬅️ Назад", callback_data=f"admin_edit_{category_key}")
    ])
    
    await callback.message.edit_text(
        f"🗑️ <b>Удаление фото из '{cat_info['name']}'</b>\n\n"
        f"Выберите фото для удаления:",
        parse_mode="HTML",
        reply_markup=keyboard
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_delete_"))
@admin_required
async def admin_delete_photo(callback: CallbackQuery):
    """
    Выполняет удаление выбранного фото.
    Обновляет нумерацию оставшихся фото и перекеширует их.
    """
    parts = callback.data.split("_")
    category_key = parts[2]
    photo_index = int(parts[3])
    
    cat_info = CATEGORIES.get(category_key)
    if not cat_info:
        await callback.answer("Неизвестная категория!")
        return
    
    folder = cat_info["folder"]
    photos = []
    if os.path.exists(folder):
        photos = [f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
        photos.sort()
    
    if photo_index >= len(photos):
        await callback.answer("Фото не найдено!")
        return
    
    photo_name = photos[photo_index]
    photo_path = os.path.join(folder, photo_name)
    
    # Удаляем файл
    os.remove(photo_path)
    if category_key == "promotions":
        promotions_db.delete_promotion(photo_name)
    
    # Обновляем нумерацию оставшихся фото
    remaining_photos = [f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
    remaining_photos.sort()
    for i, old_name in enumerate(remaining_photos, 1):
        new_name = f"{i:02d}.jpg"
        old_path = os.path.join(folder, old_name)
        new_path = os.path.join(folder, new_name)
        if old_name != new_name:
            os.rename(old_path, new_path)
    
    # Очищаем старый кеш
    photo_db.clear_category(category_key)
    
    # Перекешируем оставшиеся фото
    from utils.photo_uploader import cache_single_photo
    for new_photo_name in remaining_photos:
        new_photo_path = os.path.join(folder, new_photo_name)
        await cache_single_photo(category_key, new_photo_path, callback.message)
    
    await callback.answer(f"✅ Фото '{photo_name}' удалено! Нумерация обновлена.", show_alert=True)
    
    # Удаляем сообщение с фото
    await callback.message.delete()
    
    # Проверяем, остались ли фото
    if remaining_photos:
        # Фото остались - возвращаемся к просмотру первого фото
        updated_file_ids = photo_db.get_photos(category_key)
        if updated_file_ids:
            # Показываем первое фото (индекс 0)
            await send_photo_preview(callback.message, callback.from_user.id, category_key, updated_file_ids, 0)
        else:
            await admin_show_category_menu(callback.message, category_key)
    else:
        # Фото не осталось - возвращаемся в меню категории
        await admin_show_category_menu(callback.message, category_key)


# ==================== ПРОСМОТР ФОТО ====================

@router.callback_query(F.data.startswith("admin_view_"))
@admin_required
async def admin_view_photos(callback: CallbackQuery):
    """Начинает просмотр фото в категории с использованием кеша"""
    category_key = callback.data.split("_")[2]
    cat_info = CATEGORIES.get(category_key)
    
    if not cat_info:
        await callback.answer("Неизвестная категория!")
        return
    
    # Получаем file_id из кеша
    photo_file_ids = photo_db.get_photos(category_key)
    
    if not photo_file_ids:
        # Если кеша нет, загружаем фото через get_cached_photos
        from utils.photo_uploader import get_cached_photos
        photo_file_ids = await get_cached_photos(category_key, cat_info["folder"], callback.message)
    
    if not photo_file_ids:
        await callback.answer("В этой категории нет фото!", show_alert=True)
        return
    
    # Удаляем старое сообщение с меню категории
    try:
        await callback.message.delete()
    except:
        pass
    
    # Сохраняем состояние для навигации
    user_id = callback.from_user.id
    if not hasattr(admin_view_photos, 'user_views'):
        admin_view_photos.user_views = {}
    
    admin_view_photos.user_views[user_id] = {
        'category': category_key,
        'file_ids': photo_file_ids,
        'index': 0
    }
    
    await send_photo_preview(callback.message, user_id, category_key, photo_file_ids, 0)
    await callback.answer()


async def send_photo_preview(message: Message, user_id: int, category_key: str, photo_file_ids: list, index: int):
    """Отправляет фото из кеша по file_id для предпросмотра в админке"""
    if index >= len(photo_file_ids):
        return
    
    cat_info = CATEGORIES.get(category_key, {})
    file_id = photo_file_ids[index]
    
    # Клавиатура навигации (карусель)
    prev_index = index - 1 if index > 0 else len(photo_file_ids) - 1
    next_index = index + 1 if index < len(photo_file_ids) - 1 else 0
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="◀ Назад", callback_data=f"admin_nav_{category_key}_{prev_index}"),
            InlineKeyboardButton(text=f"{index + 1}/{len(photo_file_ids)}", callback_data="count"),
            InlineKeyboardButton(text="Вперед ▶", callback_data=f"admin_nav_{category_key}_{next_index}")
        ]
    ])
    
    # Кнопки действий
    action_buttons = [
        InlineKeyboardButton(text="🗑️ Удалить", callback_data=f"admin_delete_{category_key}_{index}"),
    ]
    
    # Для акций добавляем кнопку редактирования описания
    if cat_info.get("has_description"):
        folder = cat_info["folder"]
        photos = []
        if os.path.exists(folder):
            photos = [f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
            photos.sort()
        if index < len(photos):
            photo_name = photos[index]
            action_buttons.append(
                InlineKeyboardButton(text="📝 Редактировать описание", callback_data=f"admin_edit_promo_{photo_name}")
            )
    
    action_buttons.append(InlineKeyboardButton(text="🔙 Назад к списку", callback_data=f"admin_back_to_category_{category_key}"))
    keyboard.inline_keyboard.append(action_buttons)
    
    caption = f"{cat_info.get('emoji', '📸')} <b>Просмотр фото</b>\n\n"
    caption += f"📁 Категория: {cat_info.get('name', category_key)}\n"
    caption += f"📷 Фото {index + 1} из {len(photo_file_ids)}"
    
    # Для акций добавляем описание
    if cat_info.get("has_description"):
        folder = cat_info["folder"]
        photos = []
        if os.path.exists(folder):
            photos = [f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
            photos.sort()
        if index < len(photos):
            photo_name = photos[index]
            promo_data = promotions_db.get_promotion(photo_name)
            caption += f"\n\n📝 <b>Название акции:</b> {promo_data['title']}\n"
            caption += f"📄 <b>Описание:</b>\n{promo_data['description']}"
    
    await message.answer_photo(file_id, caption=caption, parse_mode="HTML", reply_markup=keyboard)


@router.callback_query(F.data.startswith("admin_back_to_category_"))
@admin_required
async def admin_back_to_category(callback: CallbackQuery):
    """Возврат из просмотра фото в меню категории"""
    # Извлекаем категорию правильно
    callback_data = callback.data
    
    # Убираем префикс "admin_back_to_category_"
    category_key = callback_data.replace("admin_back_to_category_", "")
    
    await callback.message.delete()
    await admin_show_category_menu(callback.message, category_key)
    await callback.answer()

@router.callback_query(F.data.startswith("admin_nav_"))
@admin_required
async def admin_nav_photo(callback: CallbackQuery):
    """Навигация при просмотре фото (предыдущее/следующее)"""
    parts = callback.data.split("_")
    category_key = parts[2]
    new_index = int(parts[3])
    
    cat_info = CATEGORIES.get(category_key)
    if not cat_info:
        await callback.answer("Неизвестная категория!")
        return
    
    # Получаем file_id из кеша
    photo_file_ids = photo_db.get_photos(category_key)
    if not photo_file_ids:
        await callback.answer("Фото не закешированы!")
        return
    
    if new_index < 0 or new_index >= len(photo_file_ids):
        await callback.answer("Достигнут конец галереи")
        return
    
    await callback.message.delete()
    await send_photo_preview(callback.message, callback.from_user.id, category_key, photo_file_ids, new_index)
    await callback.answer()


# ==================== ОЧИСТКА КЕША ====================

@router.callback_query(F.data.startswith("admin_cache_"))
@admin_required
async def admin_cache_category(callback: CallbackQuery):
    """
    Очищает кеш для конкретной категории.
    """
    category_key = callback.data.split("_")[2]
    cat_info = CATEGORIES.get(category_key)
    
    if not cat_info:
        await callback.answer("Неизвестная категория!")
        return
    
    photo_db.clear_category(category_key)
    await callback.answer(f"✅ Кеш для '{cat_info['name']}' очищен!", show_alert=True)
    await admin_show_category_menu(callback.message, category_key)


@router.callback_query(F.data == "admin_clear_cache_menu")
@admin_required
async def admin_clear_cache_menu(callback: CallbackQuery):
    """
    Меню выбора категории для очистки кеша.
    """
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])
    
    for cat_key, cat_info in CATEGORIES.items():
        keyboard.inline_keyboard.append([
            InlineKeyboardButton(
                text=f"{cat_info['emoji']} Очистить кеш '{cat_info['name']}'",
                callback_data=f"admin_clear_cache_{cat_key}"
            )
        ])
    
    keyboard.inline_keyboard.append([
        InlineKeyboardButton(text="🗑️ Очистить ВЕСЬ кеш", callback_data="admin_clear_cache_all"),
        InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back")
    ])
    
    stats = {cat_key: len(photo_db.get_photos(cat_key)) for cat_key in CATEGORIES.keys()}
    
    text = "🔄 <b>Очистка кеша фото</b>\n\n"
    for cat_key, cat_info in CATEGORIES.items():
        text += f"{cat_info['emoji']} {cat_info['name']}: {stats[cat_key]} фото в кеше\n"
    
    text += "\nВыберите, какой кеш очистить:"
    
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("admin_clear_cache_"))
@admin_required
async def admin_clear_cache_specific(callback: CallbackQuery):
    """
    Очищает кеш выбранной категории или весь кеш.
    """
    action = callback.data.split("_")[3]  # club, girls, menu, promotions, all
    
    if action == "all":
        for cat_key in CATEGORIES.keys():
            photo_db.clear_category(cat_key)
        if os.path.exists("photo_db.json"):
            os.remove("photo_db.json")
        await callback.answer("✅ Весь кеш фото очищен!", show_alert=True)
        text = "✅ <b>Весь кеш фото очищен!</b>\n\nПри следующем просмотре все фото перезагрузятся."
    else:
        cat_info = CATEGORIES.get(action)
        if cat_info:
            photo_db.clear_category(action)
            await callback.answer(f"✅ Кеш '{cat_info['name']}' очищен!", show_alert=True)
            text = f"✅ <b>Кеш {cat_info['emoji']} {cat_info['name']} очищен!</b>\n\nПри следующем просмотре фото перезагрузятся."
        else:
            await callback.answer("Неизвестная категория!")
            return
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Вернуться к выбору", callback_data="admin_clear_cache_menu")],
        [InlineKeyboardButton(text="🏠 В главное меню", callback_data="admin_back")]
    ])
    
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)


# ==================== УПРАВЛЕНИЕ АКЦИЯМИ (ОПИСАНИЯ) ====================


@router.callback_query(F.data.startswith("admin_edit_promo_"))
@admin_required
async def admin_edit_promo_form(callback: CallbackQuery, state: FSMContext):
    # Извлекаем имя файла
    photo_name = callback.data.replace("admin_edit_promo_", "")
    
    cat_info = CATEGORIES.get("promotions")
    promo_data = promotions_db.get_promotion(photo_name)
    
    await state.update_data(
        editing_photo_name=photo_name,
        editing_category="promotions"
    )
    
    await callback.answer()
    
    await callback.message.answer(
        f"✏️ <b>Редактирование акции</b>\n\n"
        f"<b>Фото:</b> {photo_name}\n"
        f"<b>Текущий заголовок:</b>\n{promo_data['title']}\n\n"
        f"<b>Текущее описание:</b>\n{promo_data['description']}\n\n"
        f"─────────────────────\n\n"
        f"<i>Чтобы изменить, отправьте сообщение в формате:\n\n"
        f"Заголовок|Описание</i>\n\n"
        f"Для отмены отправьте /cancel_admin",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_for_promo_edit)


@router.message(AdminStates.waiting_for_promo_edit)
@admin_required
async def handle_promo_edit(message: Message, state: FSMContext):
    data = await state.get_data()
    photo_name = data.get("editing_photo_name")
    category_key = data.get("editing_category")
    
    if category_key != "promotions" or not photo_name:
        await message.answer("Ошибка: можно редактировать только описание акций!")
        await state.clear()
        return
    
    if "|" not in message.text:
        await message.answer(
            "❌ Неверный формат!\n\n"
            "Используйте формат: `Заголовок|Описание`",
            parse_mode="Markdown"
        )
        return
    
    title, description = message.text.split("|", 1)
    title = title.strip()
    description = description.strip()
    
    promotions_db.update_promotion(photo_name, title, description)
    
    await message.answer(f"✅ Описание для '{photo_name}' обновлено!")
    
    # Возвращаемся к просмотру
    folder = CATEGORIES[category_key]["folder"]
    photos = []
    if os.path.exists(folder):
        photos = [f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
        photos.sort()
    
    # Находим индекс фото
    if photo_name in photos:
        new_index = photos.index(photo_name)
        file_ids = photo_db.get_photos(category_key)
        if file_ids and new_index < len(file_ids):
            await send_photo_preview(message, message.from_user.id, category_key, file_ids, new_index)
        else:
            await admin_show_category_menu(message, category_key)
    
    await state.clear()


# ==================== СТАТИСТИКА И ЭКСПОРТ ====================

@router.callback_query(F.data == "admin_stats")
@admin_required
async def admin_stats(callback: CallbackQuery):
    """
    Общая статистика бота (фото, кеш, акции).
    """
    stats = {}
    for cat_key, cat_info in CATEGORIES.items():
        folder = cat_info["folder"]
        if os.path.exists(folder):
            photos = [f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
            stats[cat_key] = len(photos)
        else:
            stats[cat_key] = 0
    
    cached = {cat_key: len(photo_db.get_photos(cat_key)) for cat_key in CATEGORIES.keys()}
    
    text = "📊 <b>Статистика бота</b>\n\n"
    for cat_key, cat_info in CATEGORIES.items():
        text += f"{cat_info['emoji']} {cat_info['name']}: {stats[cat_key]} фото, {cached[cat_key]} в кеше\n"
    
    text += f"\n📝 Акций с описанием: {len(promotions_db.get_all_promotions())}"
    
    await callback.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
        ])
    )
    await callback.answer()


@router.callback_query(F.data == "admin_export_users")
@admin_required
async def admin_export_users(callback: CallbackQuery):
    """Экспорт пользователей в Excel файл."""
    # Отладка
    users = users_db.get_all_users()
    
    if not users:
        await callback.answer("Нет пользователей для экспорта!", show_alert=True)
        return
    
    # Создаём DataFrame
    data = []
    for user in users:
        data.append({
            'User ID': user.get("user_id"),
            'Username': user.get("username", ""),
            'First Name': user.get("first_name", ""),
            'Last Name': user.get("last_name", ""),
            'Phone': user.get("phone", ""),
            'Given Name': user.get("name", ""),
            'First Visit': user.get("first_visit", "")[:19] if user.get("first_visit") else "",
            'Last Visit': user.get("last_visit", "")[:19] if user.get("last_visit") else "",
            'Bookings Count': len(user.get("bookings", []))
        })
    
    df = pd.DataFrame(data)
    
    # Сохраняем в Excel
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Users')
    
    excel_bytes = output.getvalue()
    filename = f"users_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
    await callback.message.answer_document(
        BufferedInputFile(excel_bytes, filename=filename),
        caption="📊 Экспорт пользователей выполнен в формате Excel!\n\n"
                "Файл можно открыть в Google Sheets или Microsoft Excel."
    )
    
    await callback.answer("✅ Экспорт завершён!")


@router.callback_query(F.data == "admin_user_stats")
@admin_required
async def admin_user_stats(callback: CallbackQuery):
    """Детальная статистика пользователей"""
    stats = users_db.get_statistics()    
    text = (
        "👥 <b>Статистика пользователей</b>\n\n"
        f"📊 Всего пользователей: <b>{stats['total_users']}</b>\n"
        f"📞 Оставили контакты: <b>{stats['users_with_contacts']}</b>\n"
        f"🎭 Делали брони: <b>{stats['users_with_bookings']}</b>\n"
        f"📝 Всего броней: <b>{stats['total_bookings']}</b>\n\n"
        "<b>Новые пользователи по месяцам:</b>\n"
    )
    
    for month, count in sorted(stats.get('new_users_by_month', {}).items())[-6:]:
        text += f"• {month}: {count} чел.\n"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📥 Экспорт CSV", callback_data="admin_export_users")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_back")]
    ])
    
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
    await callback.answer()


# ==================== НАВИГАЦИЯ ====================

@router.callback_query(F.data == "admin_back")
@admin_required
async def admin_back(callback: CallbackQuery):
    await show_admin_panel_edit(callback.message)
    await callback.answer()


@router.callback_query(F.data == "admin_close")
@admin_required
async def admin_close(callback: CallbackQuery):
    """
    Закрытие админ-панели (удаление сообщения).
    """
    try:
        await callback.message.delete()
    except:
        pass
    await callback.answer("Админ-панель закрыта")


# ==================== ЗАГЛУШКИ ДЛЯ НЕРЕАЛИЗОВАННЫХ ФУНКЦИЙ ====================
