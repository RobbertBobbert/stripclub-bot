from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from utils.admin_decorator import admin_required
from database.users_db import users_db
from database.mailing_db import mailing_db
from config import bot
import asyncio

router = Router()

class MailingStates(StatesGroup):
    waiting_for_content = State()
    waiting_for_text = State()
    waiting_for_confirmation = State()


async def show_mailing_menu(message: Message):
    """Показывает меню рассылок новым сообщением"""
    users_count = users_db.get_users_count()
    mailings = mailing_db.get_mailings(5)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✉️ Создать рассылку", callback_data="mailing_create")],
        [InlineKeyboardButton(text="📊 Статистика рассылок", callback_data="mailing_stats")],
        [InlineKeyboardButton(text="📝 История рассылок", callback_data="mailing_history")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back")]
    ])
    
    text = (
        "✉️ <b>Рассылка пользователям</b>\n\n"
        f"👥 Всего пользователей: <b>{users_count}</b>\n\n"
        f"📊 Последние рассылки:\n"
    )
    
    for m in mailings[:3]:
        text += f"• {m['created_at'][:10]} - {m['admin_name']}: {m['sent_count']}/{m['recipients_count']}\n"
    
    await message.answer(text, parse_mode="HTML", reply_markup=keyboard)


@router.callback_query(F.data == "admin_mailing")
@admin_required
async def admin_mailing_menu(callback: CallbackQuery, state: FSMContext):
    """Меню рассылок"""
    users_count = users_db.get_users_count()
    mailings = mailing_db.get_mailings(5)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✉️ Создать рассылку", callback_data="mailing_create")],
        [InlineKeyboardButton(text="📊 Статистика рассылок", callback_data="mailing_stats")],
        [InlineKeyboardButton(text="📝 История рассылок", callback_data="mailing_history")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back")]
    ])
    
    text = (
        "✉️ <b>Рассылка пользователям</b>\n\n"
        f"👥 Всего пользователей: <b>{users_count}</b>\n\n"
        f"📊 Последние рассылки:\n"
    )
    
    for m in mailings[:3]:
        text += f"• {m['created_at'][:10]} - {m['admin_name']}: {m['sent_count']}/{m['recipients_count']}\n"
    
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data == "mailing_create")
@admin_required
async def mailing_create(callback: CallbackQuery, state: FSMContext):
    """Начало создания рассылки"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Только текст", callback_data="mailing_type_text")],
        [InlineKeyboardButton(text="🖼️ Текст + фото", callback_data="mailing_type_photo")],
        [InlineKeyboardButton(text="🎥 Текст + видео", callback_data="mailing_type_video")],
        [InlineKeyboardButton(text="⬅️ Отмена", callback_data="admin_mailing")]
    ])
    
    await callback.message.edit_text(
        "✉️ <b>Создание рассылки</b>\n\n"
        "Выберите тип содержимого:",
        parse_mode="HTML",
        reply_markup=keyboard
    )
    await callback.answer()


@router.callback_query(F.data.startswith("mailing_type_"))
@admin_required
async def mailing_type_selected(callback: CallbackQuery, state: FSMContext):
    """Выбор типа контента"""
    print(f"DEBUG: mailing_type_selected вызван, data={callback.data}")  # Отладка
    
    # Правильно извлекаем тип
    # mailing_type_text, mailing_type_photo, mailing_type_video
    mail_type = callback.data.split("_")[2]  # text, photo, video
    print(f"DEBUG: mail_type = {mail_type}")
    
    await state.update_data(mail_type=mail_type)
    
    if mail_type == "text":
        await callback.message.edit_text(
            "✉️ <b>Создание текстовой рассылки</b>\n\n"
            "Отправьте текст сообщения для рассылки.\n\n"
            "<i>Можно использовать HTML разметку:\n"
            "• &lt;b&gt;жирный&lt;/b&gt;\n"
            "• &lt;i&gt;курсив&lt;/i&gt;\n"
            "• &lt;a href='https://...'&gt;ссылка&lt;/a&gt;</i>\n\n"
            "Для отмены отправьте /cancel_admin",
            parse_mode="HTML"
        )
        await state.set_state(MailingStates.waiting_for_text)
    
    elif mail_type in ["photo", "video"]:
        media_name = "фото" if mail_type == "photo" else "видео"
        await callback.message.edit_text(
            f"✉️ <b>Создание рассылки с {media_name}</b>\n\n"
            f"1. Отправьте {media_name}\n"
            f"2. После отправки {media_name} пришлите текст сообщения\n\n"
            f"<i>Для отмены отправьте /cancel_admin</i>",
            parse_mode="HTML"
        )
        await state.set_state(MailingStates.waiting_for_content)
    
    else:
        await callback.answer("Неизвестный тип рассылки!")
        return
    
    await callback.answer()


@router.message(MailingStates.waiting_for_content)
@admin_required
async def mailing_content_received(message: Message, state: FSMContext):
    """Получение медиа-контента"""
    data = await state.get_data()
    mail_type = data.get("mail_type")
    
    media_id = None
    media_type = None
    
    if mail_type == "photo" and message.photo:
        media_id = message.photo[-1].file_id
        media_type = "photo"
        await message.answer(
            "✅ Фото получено!\n\n"
            "Теперь отправьте текст сообщения (отдельным сообщением).\n"
            "Этот текст будет подписью к фото.\n\n"
            "Для отмены отправьте /cancel_admin"
        )
        await state.update_data(media_id=media_id, media_type=media_type)
        await state.set_state(MailingStates.waiting_for_text)
    
    elif mail_type == "video" and message.video:
        media_id = message.video.file_id
        media_type = "video"
        await message.answer(
            "✅ Видео получено!\n\n"
            "Теперь отправьте текст сообщения (отдельным сообщением).\n"
            "Этот текст будет подписью к видео.\n\n"
            "Для отмены отправьте /cancel_admin"
        )
        await state.update_data(media_id=media_id, media_type=media_type)
        await state.set_state(MailingStates.waiting_for_text)
    
    else:
        await message.answer(f"❌ Пожалуйста, отправьте {mail_type} (не документ)")


@router.message(MailingStates.waiting_for_text)
@admin_required
async def mailing_text_received(message: Message, state: FSMContext):
    """Получение текста рассылки"""
    data = await state.get_data()
    mail_type = data.get("mail_type", "text")
    text = message.text
    
    if not text:
        await message.answer(
            "❌ Пожалуйста, отправьте текст сообщения.\n\n"
            "Для отмены отправьте /cancel_admin"
        )
        return
    
    await state.update_data(text=text)
    
    # Показываем превью рассылки
    users = users_db.get_all_users()
    users_count = len(users)
    media_id = data.get("media_id")
    media_type = data.get("media_type")
    
    preview_text = (
        "📨 <b>Предпросмотр рассылки</b>\n\n"
        f"<b>Тип:</b> {mail_type}\n"
        f"<b>Получателей:</b> {users_count}\n\n"
        "<b>Текст сообщения:</b>\n"
        f"{text}\n\n"
        "👆 Именно так увидят сообщение пользователи"
    )
    
    # Отправляем превью
    try:
        if media_id and media_type == "photo":
            await message.answer_photo(media_id, caption=preview_text, parse_mode="HTML")
        elif media_id and media_type == "video":
            await message.answer_video(media_id, caption=preview_text, parse_mode="HTML")
        else:
            await message.answer(preview_text, parse_mode="HTML")
    except Exception as e:
        print(f"Ошибка предпросмотра: {e}")
        await message.answer(preview_text, parse_mode="HTML")
    
    # Кнопки подтверждения
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Отправить рассылку", callback_data="mailing_send")],
        [InlineKeyboardButton(text="✏️ Редактировать текст", callback_data="mailing_edit")],
        [InlineKeyboardButton(text="❌ Отменить", callback_data="admin_mailing")]
    ])
    
    await message.answer(
        "⚠️ <b>Внимание!</b>\n\n"
        "Рассылка будет отправлена ВСЕМ пользователям бота.\n"
        "Это действие нельзя отменить.\n\n"
        "Подтвердите отправку:",
        parse_mode="HTML",
        reply_markup=keyboard
    )
    await state.set_state(MailingStates.waiting_for_confirmation)


@router.callback_query(F.data == "mailing_edit")
@admin_required
async def mailing_edit(callback: CallbackQuery, state: FSMContext):
    """Редактирование текста"""
    await callback.message.answer(
        "✏️ Отправьте новый текст сообщения:\n\n"
        "Для отмены отправьте /cancel_admin"
    )
    await state.set_state(MailingStates.waiting_for_text)
    await callback.answer()


@router.callback_query(F.data == "mailing_send")
@admin_required
async def mailing_send(callback: CallbackQuery, state: FSMContext):
    """Отправка рассылки"""
    data = await state.get_data()
    users = users_db.get_all_users()
    
    if not users:
        await callback.message.answer("❌ Нет пользователей для рассылки!")
        await state.clear()
        return
    
    text = data.get("text")
    if not text:
        await callback.message.answer("❌ Ошибка: текст сообщения отсутствует!")
        await state.clear()
        return
    
    # Удаляем сообщение с предпросмотром
    await callback.message.delete()
    
    await callback.message.answer(
        f"🚀 Начинаю рассылку {len(users)} пользователям...\n"
        f"Это может занять некоторое время."
    )
    
    sent_count = 0
    failed_count = 0
    media_id = data.get("media_id")
    media_type = data.get("media_type")
    
    for user in users:
        try:
            user_id = user.get("user_id")
            if not user_id:
                continue
            
            if media_id and media_type == "photo":
                await bot.send_photo(user_id, media_id, caption=text, parse_mode="HTML")
            elif media_id and media_type == "video":
                await bot.send_video(user_id, media_id, caption=text, parse_mode="HTML")
            else:
                await bot.send_message(user_id, text, parse_mode="HTML")
            
            sent_count += 1
            await asyncio.sleep(0.05)
            
        except Exception as e:
            failed_count += 1
            print(f"Ошибка отправки пользователю {user_id}: {e}")
    
    # Сохраняем информацию о рассылке
    mailing_db.add_mailing(
        admin_id=callback.from_user.id,
        admin_name=callback.from_user.full_name,
        content_type=data.get("mail_type", "text"),
        text=text,
        media_id=media_id,
        media_type=media_type,
        recipients_count=len(users),
        sent_count=sent_count
    )
    
    # Кнопка для возврата в меню рассылок
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Вернуться в меню рассылок", callback_data="admin_mailing")]
    ])
    
    result_text = (
        "✅ <b>Рассылка завершена!</b>\n\n"
        f"📤 Отправлено: {sent_count}\n"
        f"❌ Ошибок: {failed_count}\n"
        f"👥 Всего: {len(users)}"
    )
    
    await callback.message.answer(result_text, parse_mode="HTML", reply_markup=keyboard)
    await state.clear()
    await callback.answer()


@router.callback_query(F.data == "mailing_stats")
@admin_required
async def mailing_stats(callback: CallbackQuery):
    """Статистика рассылок"""
    mailings = mailing_db.get_mailings(20)
    users_count = users_db.get_users_count()
    
    total_sent = sum(m["sent_count"] for m in mailings)
    total_recipients = sum(m["recipients_count"] for m in mailings)
    
    text = (
        "📊 <b>Статистика рассылок</b>\n\n"
        f"👥 Всего пользователей: {users_count}\n"
        f"✉️ Всего рассылок: {len(mailings)}\n"
        f"📨 Всего отправлено: {total_sent}\n"
        f"🎯 Всего получателей: {total_recipients}\n\n"
    )
    
    if mailings:
        text += "<b>Последние 5 рассылок:</b>\n"
        for m in mailings[:5]:
            text += f"• {m['created_at'][:10]} - {m['admin_name']}: {m['sent_count']}/{m['recipients_count']}\n"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_mailing")]
    ])
    
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data == "mailing_history")
@admin_required
async def mailing_history(callback: CallbackQuery):
    """История рассылок"""
    mailings = mailing_db.get_mailings(10)
    
    if not mailings:
        text = "📝 История рассылок пуста"
    else:
        text = "📝 <b>История рассылок</b>\n\n"
        for m in mailings:
            text += (
                f"<b>#{m['id']}</b> - {m['created_at'][:16]}\n"
                f"👤 {m['admin_name']}\n"
                f"📤 {m['sent_count']}/{m['recipients_count']}\n"
                f"📋 {m['content_type']}\n"
                f"────────────────────\n"
            )
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_mailing")]
    ])
    
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
    await callback.answer()