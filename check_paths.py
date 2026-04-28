import os
from pathlib import Path

BASE_DIR = Path(__file__).parent
print(f"📁 Корень проекта: {BASE_DIR}")
print(f"📁 Текущая директория: {os.getcwd()}")
print()

folders = ["photos/club", "photos/girls", "photos/menu", "photos/promotions"]

for folder in folders:
    full_path = BASE_DIR / folder
    print(f"\nПроверяем: {folder}")
    print(f"  Абсолютный путь: {full_path}")
    
    if os.path.exists(full_path):
        print(f"  ✅ Папка существует")
        files = [f for f in os.listdir(full_path) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
        print(f"  📷 Найдено фото: {len(files)}")
        for f in files[:3]:
            print(f"    - {f}")
    else:
        print(f"  ❌ Папка НЕ существует!")
        # Создаем папку
        os.makedirs(full_path, exist_ok=True)
        print(f"  ✅ Папка создана: {full_path}")