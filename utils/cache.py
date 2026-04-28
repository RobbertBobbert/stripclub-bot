import os
import aiofiles
from typing import List


async def cache_photos(source_folder: str, cache_folder: str) -> List[str]:
    """
    Кеширует фото из исходной папки в папку кеша
    Возвращает список путей к кешированным фото
    """
    os.makedirs(cache_folder, exist_ok=True)

    if not os.path.exists(source_folder):
        return []

    cached_photos = []

    for photo_name in os.listdir(source_folder):
        if photo_name.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
            source_path = os.path.join(source_folder, photo_name)
            cache_path = os.path.join(cache_folder, photo_name)

            # Если фото еще не в кеше, копируем его
            if not os.path.exists(cache_path):
                try:
                    async with aiofiles.open(source_path, 'rb') as source_file:
                        content = await source_file.read()
                    async with aiofiles.open(cache_path, 'wb') as cache_file:
                        await cache_file.write(content)
                except Exception as e:
                    print(f"Ошибка кеширования {photo_name}: {e}")
                    continue

            cached_photos.append(cache_path)

    return cached_photos