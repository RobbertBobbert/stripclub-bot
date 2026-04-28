import json
import os

PROMOTIONS_DB_FILE = "promotions_data.json"

class PromotionsDatabase:
    def __init__(self):
        self.db = self._load_db()
    
    def _load_db(self):
        if os.path.exists(PROMOTIONS_DB_FILE):
            try:
                with open(PROMOTIONS_DB_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def _save_db(self):
        with open(PROMOTIONS_DB_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.db, f, ensure_ascii=False, indent=2)
    
    def get_promotion(self, filename: str) -> dict:
        """Получает данные акции по имени файла"""
        if filename in self.db:
            return self.db[filename]
        return {
            "title": f"🎁 Акция",
            "description": "Описание акции..."
        }
    
    def update_promotion(self, filename: str, title: str, description: str):
        """Обновляет данные акции по имени файла"""
        self.db[filename] = {
            "title": title,
            "description": description
        }
        self._save_db()
    
    def delete_promotion(self, filename: str):
        """Удаляет данные акции при удалении фото"""
        if filename in self.db:
            del self.db[filename]
            self._save_db()
    
    def get_all_promotions(self) -> dict:
        return self.db
    
# Глобальный экземпляр
promotions_db = PromotionsDatabase()