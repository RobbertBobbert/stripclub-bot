import json
import os
from datetime import datetime
from typing import List, Dict

MAILING_DB_FILE = "mailings.json"

class MailingDatabase:
    def __init__(self):
        self.db = self._load_db()
    
    def _load_db(self) -> Dict:
        if os.path.exists(MAILING_DB_FILE):
            try:
                with open(MAILING_DB_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return {"mailings": [], "last_id": 0}
        return {"mailings": [], "last_id": 0}
    
    def _save_db(self):
        with open(MAILING_DB_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.db, f, ensure_ascii=False, indent=2)
    
    def add_mailing(self, admin_id: int, admin_name: str, content_type: str, 
                    text: str = None, media_id: str = None, media_type: str = None,
                    recipients_count: int = 0, sent_count: int = 0):
        mailing_id = self.db["last_id"] + 1
        self.db["mailings"].append({
            "id": mailing_id,
            "admin_id": admin_id,
            "admin_name": admin_name,
            "content_type": content_type,
            "text": text,
            "media_id": media_id,
            "media_type": media_type,
            "recipients_count": recipients_count,
            "sent_count": sent_count,
            "created_at": datetime.now().isoformat(),
            "status": "completed"
        })
        self.db["last_id"] = mailing_id
        self._save_db()
        return mailing_id
    
    def get_mailings(self, limit: int = 10) -> List[Dict]:
        return self.db["mailings"][-limit:][::-1]

mailing_db = MailingDatabase()