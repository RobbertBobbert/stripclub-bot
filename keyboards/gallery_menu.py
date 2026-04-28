from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

def get_gallery_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🏢 Наш клуб"), KeyboardButton(text="💃 Девочки")],
            [KeyboardButton(text="⬅️ Назад")]
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )

def get_navigation_keyboard(current_index: int, total_photos: int, category: str, back_callback: str = "back_to_gallery"):
    """Клавиатура для навигации по фото (карусель)"""
    # Вычисляем индексы для зацикленной навигации
    prev_index = current_index - 1 if current_index > 0 else total_photos - 1
    next_index = current_index + 1 if current_index < total_photos - 1 else 0
    
    # Текст кнопки назад
    back_text = "🔙 В галерею" if back_callback == "back_to_gallery" else "🔙 В главное меню"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="◀ Назад", callback_data=f"nav_{category}_{prev_index}"),
            InlineKeyboardButton(text=f"{current_index + 1}/{total_photos}", callback_data="count"),
            InlineKeyboardButton(text="Вперед ▶", callback_data=f"nav_{category}_{next_index}")
        ],
        [InlineKeyboardButton(text=back_text, callback_data=back_callback)]
    ])
    
    return keyboard