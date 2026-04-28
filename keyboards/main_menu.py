from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

def get_main_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎭 Бронирование")],
            [KeyboardButton(text="📍 Как нас найти"), KeyboardButton(text="📋 Меню")],
            [KeyboardButton(text="📸 Галерея"), KeyboardButton(text="🎁 Акции")] 
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
        input_field_placeholder="Выберите опцию..."
    )