from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from keyboards.main_menu import get_main_menu
from database.users_db import users_db

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    # Сохраняем полную информацию о пользователе
    users_db.add_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
        language_code=message.from_user.language_code
    )
    
    # Очищаем состояние
    await state.clear()
    
    welcome_text = (
        "🎭 Добро пожаловать в наш элитный стрип-клуб!\n\n"
        "Здесь вы можете:\n"
        "• 🎭 Забронировать столик\n"
        "• 📍 Узнать как нас найти\n"
        "• 📋 Посмотреть меню бара\n"
        "• 📸 Посмотреть галерею\n"
        "• 🎁 Узнать об акциях\n\n"
        "Выберите нужный вариант из меню ниже:"
    )
    
    await message.answer(welcome_text, reply_markup=get_main_menu())

@router.message(Command("test"))
async def cmd_test(message: Message):
    """Тестовая команда для проверки работы бота"""
    await message.answer("✅ Бот работает корректно!")

@router.message(Command("cancel"))
async def cancel_any_state(message: Message, state: FSMContext):
    """Глобальная отмена любого состояния"""
    current_state = await state.get_state()
    if current_state is not None:
        await state.clear()
        await message.answer(
            "❌ Действие отменено.\n"
            "Вы вернулись в главное меню:",
            reply_markup=get_main_menu()
        )
    else:
        await message.answer("Нет активных действий для отмены.")

@router.message(F.text == "⬅️ Назад")
async def back_to_main(message: Message, state: FSMContext):
    """Возврат в главное меню с очисткой состояния"""
    await state.clear()
    await message.answer("Главное меню:", reply_markup=get_main_menu())