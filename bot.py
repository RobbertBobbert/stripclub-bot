import asyncio
import logging
from config import bot, dp
from handlers.start import router as start_router
from handlers.booking import router as booking_router
from handlers.location import router as location_router
from handlers.gallery import router as gallery_router
from handlers.menu import router as menu_router
from middleware.clear_state import ClearStateMiddleware
from handlers.promotions import router as promotions_router
from handlers.admin import router as admin_router
from handlers.admin_mailing import router as mailing_router  # Добавляем импорт



async def main():
    # Подключаем middleware
    dp.message.middleware(ClearStateMiddleware())

    # Регистрируем роутеры
    dp.include_router(start_router)
    dp.include_router(booking_router)
    dp.include_router(location_router)
    dp.include_router(gallery_router)
    dp.include_router(menu_router)
    dp.include_router(promotions_router)
    dp.include_router(admin_router)
    dp.include_router(mailing_router)  # Добавляем роутер рассылок

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
    )

    print("✅ Бот запускается...")
    print("🤖 Бот работает! Для остановки нажмите Ctrl+C")

    try:
        await dp.start_polling(bot)
    except KeyboardInterrupt:
        print("❌ Бот остановлен пользователем")
    except Exception as e:
        print(f"❌ Произошла ошибка: {e}")
    finally:
        print("👋 Бот завершил работу")


if __name__ == "__main__":
    asyncio.run(main())