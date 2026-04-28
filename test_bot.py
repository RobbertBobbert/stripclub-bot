import asyncio
import sys
import os

# Добавляем текущую директорию в путь
sys.path.append(os.path.dirname(__file__))


async def test_bot():
    try:
        from config import bot
        print("✅ Конфигурация бота загружена")

        # Проверяем соединение с Telegram
        me = await bot.get_me()
        print(f"✅ Бот подключен: @{me.username} ({me.first_name})")

        await bot.session.close()
        print("✅ Тест завершен успешно!")

    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_bot())