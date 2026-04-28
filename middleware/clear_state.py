from aiogram import BaseMiddleware
from aiogram.types import Message
from typing import Callable, Dict, Any, Awaitable


class ClearStateMiddleware(BaseMiddleware):
    async def __call__(
            self,
            handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
            event: Message,
            data: Dict[str, Any]
    ) -> Any:
        # Если пользователь нажал кнопку главного меню (кроме бронирования)
        # очищаем состояние
        state = data.get("state")
        main_menu_buttons = ["📍 Как нас найти", "📋 Меню", "📸 Галерея", "⬅️ Назад"]

        if event.text in main_menu_buttons and state:
            current_state = await state.get_state()
            if current_state:
                await state.clear()

        return await handler(event, data)