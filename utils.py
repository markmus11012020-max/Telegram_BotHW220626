from functools import wraps
from aiogram.types import Message


def check_empty_tasks(handler_func):
    """
    Декоратор для проверки наличия задач перед выполнением handler-функции
    """
    @wraps(handler_func)
    async def wrapper(message: Message):
        from database import get_all_tasks
        tasks = await get_all_tasks()
        
        if not tasks:
            await message.answer("Список задач пуст")
            return
        
        # Если список задач не пуст, продолжаем выполнение оригинальной функции
        return await handler_func(message, tasks)
    
    return wrapper