from aiogram import Router, F
from aiogram.types import Message, FSInputFile
from utils.admin_decorator import admin_required
from database.photo_db import photo_db
import os
import shutil

router = Router()

@router.message(F.photo)
@admin_required
async def handle_admin_photo(message: Message):
    """Обработка загрузки фото от админа"""
    # Определяем, в какую категорию сохранять
    # По умолчанию - последняя выбранная категория
    
    # Для простоты - спрашиваем категорию
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏢 Наш клуб", callback_data="save_club")],
        [InlineKeyboardButton(text="💃 Девочки", callback_data="save_girls")],
        [InlineKeyboardButton(text="📋 Меню", callback_data="save_menu")],
        [InlineKeyboardButton(text="🎁 Акции", callback_data="save_promotions")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="save_cancel")]
    ])
    
    # Временное сохранение file_id
    photo = message.photo[-1]
    await message.answer(
        "📸 В какую категорию сохранить это фото?",
        reply_markup=keyboard
    )
    
    # Сохраняем file_id для последующего использования
    # В реальном коде нужно сохранить в FSM или временное хранилище

@router.message(F.document)
@admin_required
async def handle_admin_document(message: Message):
    """Обработка загрузки документов (фото в high quality)"""
    if message.document.mime_type.startswith('image/'):
        await handle_admin_photo(message)