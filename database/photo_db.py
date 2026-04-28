import json
import os
from typing import Dict, List

PHOTO_DB_FILE = "photo_db.json"

class PhotoDatabase:
    def __init__(self):
        self.db = self._load_db()
    
    def _load_db(self) -> Dict:
        """Загружает базу данных из файла"""
        if os.path.exists(PHOTO_DB_FILE):
            try:
                with open(PHOTO_DB_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def _save_db(self):
        """Сохраняет базу данных в файл"""
        with open(PHOTO_DB_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.db, f, ensure_ascii=False, indent=2)
    
    def get_photos(self, category: str) -> List[str]:
        """Получает список file_id для категории"""
        return self.db.get(category, [])
    
    def add_photo(self, category: str, file_id: str):
        """Добавляет file_id в категорию"""
        if category not in self.db:
            self.db[category] = []
        
        if file_id not in self.db[category]:
            self.db[category].append(file_id)
            self._save_db()
    
    def clear_category(self, category: str):
        """Очищает категорию"""
        if category in self.db:
            self.db[category] = []
            self._save_db()
    
    def is_category_cached(self, category: str) -> bool:
        """Проверяет, есть ли закешированные фото для категории"""
        return category in self.db and len(self.db[category]) > 0

# Глобальный экземпляр базы данных
photo_db = PhotoDatabase()