import json
import os
from datetime import datetime
from typing import List, Dict, Optional

USERS_DB_FILE = "users.json"

import os
import json
from datetime import datetime
from typing import List, Dict, Optional

USERS_DB_FILE = "users.json"

class UsersDatabase:
    def __init__(self):
        self.db = self._load_db()
    
    def _load_db(self) -> Dict:
        """Загружает базу пользователей"""
        # Диагностика: выводим путь и проверяем существование файла
        current_dir = os.getcwd()
        file_path = os.path.join(current_dir, USERS_DB_FILE)

        
        if os.path.exists(file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data
            except Exception as e:
                return {}
        else:
            # Ищем в parent директории
            parent_dir = os.path.dirname(current_dir)
            file_path_parent = os.path.join(parent_dir, USERS_DB_FILE)
            
            if os.path.exists(file_path_parent):
                try:
                    with open(file_path_parent, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        return data
                except Exception as e:
                    return {}
            
            return {}
    
    # ... остальные методы без изменений
    
    def _save_db(self):
        """Сохраняет базу пользователей"""
        with open(USERS_DB_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.db, f, ensure_ascii=False, indent=2)
    
    def add_user(self, user_id: int, username: str = None, first_name: str = None, 
                 last_name: str = None, language_code: str = None):
        """Добавляет нового пользователя или обновляет информацию"""
        user_id_str = str(user_id)
        current_time = datetime.now().isoformat()
        
        if user_id_str not in self.db:
            # Новый пользователь
            self.db[user_id_str] = {
                "user_id": user_id,
                "username": username,
                "first_name": first_name,
                "last_name": last_name,
                "language_code": language_code,
                "first_visit": current_time,
                "last_visit": current_time,
                "phone": None,  # Будет заполнен при бронировании
                "name": None,   # Будет заполнен при бронировании
                "bookings": []
            }
            self._save_db()
            return True  # Новый пользователь
        else:
            # Обновляем информацию о существующем пользователе
            self.db[user_id_str]["username"] = username
            self.db[user_id_str]["first_name"] = first_name
            self.db[user_id_str]["last_name"] = last_name
            self.db[user_id_str]["language_code"] = language_code
            self.db[user_id_str]["last_visit"] = current_time
            self._save_db()
            return False  # Существующий пользователь
    
    def update_user_info(self, user_id: int, phone: str = None, name: str = None):
        """Обновляет информацию о пользователе (телефон и имя при бронировании)"""
        user_id_str = str(user_id)
        if user_id_str in self.db:
            if phone:
                self.db[user_id_str]["phone"] = phone
            if name:
                self.db[user_id_str]["name"] = name
            self._save_db()
            return True
        return False
    
    def get_user(self, user_id: int) -> Optional[Dict]:
        """Получает информацию о пользователе"""
        user_id_str = str(user_id)
        return self.db.get(user_id_str)
    
    def get_all_users(self) -> List[Dict]:
        """Получает всех пользователей"""
        return list(self.db.values())
    
    def get_user_ids(self) -> List[int]:
        """Получает список ID всех пользователей"""
        return [int(uid) for uid in self.db.keys()]
    
    def get_users_count(self) -> int:
        """Получает количество пользователей"""
        return len(self.db)
    
    def get_users_with_contacts(self) -> List[Dict]:
        """Получает пользователей, которые оставили контакты"""
        return [u for u in self.db.values() if u.get("phone") or u.get("name")]
    
    def add_booking(self, user_id: int, booking_data: dict):
        """Добавляет информацию о бронировании пользователю"""
        user_id_str = str(user_id)
        if user_id_str in self.db:
            # Создаем копию данных бронирования
            booking_copy = booking_data.copy()
            booking_copy["timestamp"] = datetime.now().isoformat()
            booking_copy["booking_id"] = len(self.db[user_id_str]["bookings"]) + 1
            
            self.db[user_id_str]["bookings"].append(booking_copy)
            
            # Обновляем телефон и имя пользователя, если они были указаны
            if booking_data.get("phone"):
                self.db[user_id_str]["phone"] = booking_data["phone"]
            if booking_data.get("name"):
                self.db[user_id_str]["name"] = booking_data["name"]
            
            self._save_db()
            return True
        return False
    
    def get_user_bookings(self, user_id: int) -> List[Dict]:
        """Получает все бронирования пользователя"""
        user_id_str = str(user_id)
        if user_id_str in self.db:
            return self.db[user_id_str].get("bookings", [])
        return []
    
    def get_statistics(self) -> Dict:
        """Получает статистику по пользователям"""
        users = self.get_all_users()
        
        total_users = len(users)
        users_with_contacts = len([u for u in users if u.get("phone")])
        users_with_bookings = len([u for u in users if u.get("bookings")])
        total_bookings = sum(len(u.get("bookings", [])) for u in users)
        
        # Подсчет по месяцам
        from collections import Counter
        months = Counter()
        for user in users:
            first_visit = user.get("first_visit", "")
            if first_visit:
                month = first_visit[:7]  # YYYY-MM
                months[month] += 1
        
        return {
            "total_users": total_users,
            "users_with_contacts": users_with_contacts,
            "users_with_bookings": users_with_bookings,
            "total_bookings": total_bookings,
            "new_users_by_month": dict(months),
            "last_updated": datetime.now().isoformat()
        }
            
users_db = UsersDatabase()