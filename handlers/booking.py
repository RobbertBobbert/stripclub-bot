from aiogram import F, Router
from aiogram.types import Message
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from datetime import datetime
import re
from config import bot, ADMIN_GROUP_ID
from keyboards.main_menu import get_main_menu
from database.users_db import users_db


class BookingStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()


router = Router()

# Кнопки главного меню, которые должны прерывать бронирование
MAIN_MENU_BUTTONS = ["🎭 Бронирование", "📍 Как нас найти", "📋 Меню", "📸 Галерея", "⬅️ Назад"]


async def cancel_booking(message: Message, state: FSMContext):
    """Универсальная функция отмены бронирования"""
    await state.clear()
    await message.answer("❌ Бронирование отменено.")


@router.message(F.text == "🎭 Бронирование")
async def start_booking(message: Message, state: FSMContext):
    # Если уже в процессе бронирования, перезапускаем
    current_state = await state.get_state()
    if current_state in [BookingStates.waiting_for_name, BookingStates.waiting_for_phone]:
        await cancel_booking(message, state)

    await message.answer(
        "🎭 <b>Бронирование столика</b>\n\n"
        "Пожалуйста, введите ваше имя:",
        reply_markup=get_main_menu(),
        parse_mode="HTML"
    )
    await state.set_state(BookingStates.waiting_for_name)


@router.message(BookingStates.waiting_for_name)
async def process_name(message: Message, state: FSMContext):
    # Проверяем, не нажал ли пользователь кнопку главного меню
    if message.text in MAIN_MENU_BUTTONS:
        await cancel_booking(message, state)
        # Небольшая задержка чтобы сообщение об отмене показалось первым
        await handle_main_menu_button(message, message.text)
        return

    name = message.text.strip()
    if len(name) < 2:
        await message.answer("Пожалуйста, введите корректное имя (минимум 2 символа):")
        return

    await state.update_data(name=name)
    await message.answer(
        f"✅ Имя сохранено: {name}\n\n"
        "Теперь введите ваш номер телефона:"
    )
    await state.set_state(BookingStates.waiting_for_phone)


@router.message(BookingStates.waiting_for_phone)
async def process_phone(message: Message, state: FSMContext):
    # Проверяем, не нажал ли пользователь кнопку главного меню
    if message.text in MAIN_MENU_BUTTONS:
        await cancel_booking(message, state)
        # Небольшая задержка чтобы сообщение об отмене показалось первым
        await handle_main_menu_button(message, message.text)
        return

    phone = message.text.strip()

    # Простая валидация телефона
    cleaned_phone = re.sub(r'[^\d+]', '', phone)
    if len(cleaned_phone) < 10:
        await message.answer("Пожалуйста, введите корректный номер телефона:")
        return

    user_data = await state.get_data()

    # Сообщение пользователю
    await message.answer(
        "✅ Спасибо за вашу заявку на бронирование!\n\n"
        "Наш администратор свяжется с вами в ближайшее время "
        "для подтверждения брони и уточнения деталей.\n\n"
        "Ждем вас в нашем клубе! 🎭",
        reply_markup=get_main_menu()
    )

    # Сообщение администраторам
    booking_time = datetime.now().strftime("%d.%m.%Y в %H:%M")
    username = f"@{message.from_user.username}" if message.from_user.username else "не указан"

    admin_message = (
        "🎭 <b>НОВАЯ ЗАЯВКА НА БРОНИРОВАНИЕ</b>\n"
        "────────────────────\n"
        f"🕒 <b>Время заявки:</b> {booking_time}\n"
        f"👤 <b>Имя гостя:</b> {user_data['name']}\n"
        f"📞 <b>Телефон:</b> {phone}\n"
        f"🔗 <b>Telegram:</b> {username}\n"
        f"🆔 <b>User ID:</b> {message.from_user.id}\n"
        "────────────────────\n"
        "<i>Не забудьте перезвонить для подтверждения!</i>"
    )

    try:
        if ADMIN_GROUP_ID:
            await bot.send_message(ADMIN_GROUP_ID, admin_message)
        else:
            print("ADMIN_GROUP_ID не установлен. Сообщение для админов:")
            print(admin_message)
    except Exception as e:
        print(f"Ошибка отправки сообщения администраторам: {e}")


    # Сохраняем бронирование в профиль пользователя с обновлением контактов
    users_db.add_booking(message.from_user.id, {
        "name": user_data['name'],
        "phone": phone,
        "booking_time": booking_time,
        "username": message.from_user.username,
        "status": "pending"  # pending, confirmed, cancelled
    })

    # Также обновляем контактную информацию пользователя
    users_db.update_user_info(
        user_id=message.from_user.id,
        phone=phone,
        name=user_data['name']
    )

    await state.clear()


async def handle_main_menu_button(message: Message, button_text: str):
    """Обрабатывает нажатия кнопок главного меню"""
    # Добавляем небольшую задержку чтобы сообщение об отмене успело показаться
    import asyncio
    await asyncio.sleep(0.5)

    if button_text == "📍 Как нас найти":
        from handlers.location import show_location
        await show_location(message)
    elif button_text == "📋 Меню":
        from handlers.menu import show_menu
        await show_menu(message)
    elif button_text == "📸 Галерея":
        from handlers.gallery import show_gallery
        await show_gallery(message)
    elif button_text == "⬅️ Назад":
        await message.answer("Главное меню:", reply_markup=get_main_menu())
    elif button_text == "🎭 Бронирование":
        # Перезапускаем бронирование
        await start_booking(message, message.state)