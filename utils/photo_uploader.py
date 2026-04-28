import os
import asyncio
from typing import List
from pathlib import Path
from aiogram.types import FSInputFile
from config import bot
from database.photo_db import photo_db
from aiogram.types import FSInputFile, Message

# Корень проекта - папка на уровень выше (где находится bot.py)
BASE_DIR = Path(__file__).parent.parent

async def upload_photos_to_telegram(category: str, folder_path: str, message) -> List[str]:
    """
    Загружает фото через отправку пользователю и возвращает file_id
    """
    # Формируем правильный абсолютный путь
    # Если folder_path уже абсолютный или начинается с photos/, то корректируем
    if not os.path.isabs(folder_path):
        # Проверяем разные возможные варианты путей
        possible_paths = [
            folder_path,  # как есть
            str(BASE_DIR / folder_path),  # относительно корня проекта
            str(BASE_DIR / "photos" / category),  # photos/category
        ]
        
        full_path = None
        for path in possible_paths:
            if os.path.exists(path):
                full_path = path
                break
        
        if full_path is None:
            print(f"❌ Папка не найдена. Искали в: {possible_paths}")
            print(f"📁 Текущая директория: {os.getcwd()}")
            print(f"📁 BASE_DIR: {BASE_DIR}")
            return []
        
        folder_path = full_path
    
    if not os.path.exists(folder_path):
        print(f"❌ Папка не найдена: {folder_path}")
        return []
    
    # Получаем список фото файлов
    photo_files = []
    for file in os.listdir(folder_path):
        if file.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
            photo_files.append(file)
    
    photo_files.sort()
    
    if not photo_files:
        print(f"⚠️ В папке {folder_path} нет фото")
        return []
    
    file_ids = []
    
    # Загружаем каждое фото, отправляя пользователю
    for photo_name in photo_files:
        try:
            photo_path = os.path.join(folder_path, photo_name)
            
            # Отправляем фото пользователю
            sent_message = await message.answer_photo(
                photo=FSInputFile(photo_path),
                caption=f"Загрузка кеша: {category}..."
            )
            
            # Сохраняем file_id
            file_id = sent_message.photo[-1].file_id
            file_ids.append(file_id)
            
            # Сохраняем в базу
            photo_db.add_photo(category, file_id)
            
            print(f"✅ Загружено фото: {category}/{photo_name}")
            
            # Удаляем служебное сообщение
            await sent_message.delete()
            
            # Небольшая задержка
            await asyncio.sleep(0.5)
            
        except Exception as e:
            print(f"❌ Ошибка загрузки фото {photo_name}: {e}")
            continue
    
    return file_ids


async def cache_single_photo(category: str, photo_path: str, message: Message) -> str:
    """
    Кеширует одно фото, отправляя его пользователю и получая file_id
    """
    try:
        sent_message = await message.answer_photo(
            photo=FSInputFile(photo_path),
            caption=f"Кеширование: {category}"
        )
        
        file_id = sent_message.photo[-1].file_id
        photo_db.add_photo(category, file_id)
        
        # Удаляем служебное сообщение
        await sent_message.delete()
        
        print(f"✅ Закешировано фото: {category}/{os.path.basename(photo_path)}")
        return file_id
    except Exception as e:
        print(f"❌ Ошибка кеширования {photo_path}: {e}")
        return None


async def get_cached_photos(category: str, folder_path: str, message) -> List[str]:
    """
    Получает закешированные фото или загружает новые
    """
    # Проверяем, есть ли уже закешированные фото
    cached_photos = photo_db.get_photos(category)
    
    if cached_photos:
        print(f"✅ Используются кешированные фото для {category} ({len(cached_photos)} шт.)")
        return cached_photos
    
    # Если нет кеша, загружаем фото
    print(f"🔄 Загружаем фото для {category}...")
    print(f"📁 Путь к папке: {folder_path}")
    await message.answer(f"🔄 Загружаем фото {category}... Это может занять несколько секунд при первом открытии")
    return await upload_photos_to_telegram(category, folder_path, message)