import re
import io
from aiogram import Router
from aiogram.types import Message, BufferedInputFile
from aiogram.filters import Command
from datetime import datetime
import csv
import time
from collections import defaultdict

from database import add_task, get_all_tasks

router = Router()

# Словарь для отслеживания количества команд от каждого пользователя
user_command_counts = defaultdict(list)

# Максимальное количество команд в минуту
MAX_COMMANDS_PER_MINUTE = 10


def check_rate_limit(user_id: int) -> bool:
    """
    Проверяет, не превышает ли пользователь лимит команд
    """
    now = time.time()
    # Удаляем старые записи (старше 60 секунд)
    user_command_counts[user_id] = [
        timestamp for timestamp in user_command_counts[user_id] 
        if now - timestamp < 60
    ]
    
    # Проверяем лимит
    if len(user_command_counts[user_id]) >= MAX_COMMANDS_PER_MINUTE:
        return False
    
    # Добавляем текущее время
    user_command_counts[user_id].append(now)
    return True


def escape_csv_field(field):
    """
    Экранирует специальные символы в поле CSV
    """
    # Преобразуем в строку, если нужно
    field = str(field) if field is not None else ""
    # Если поле содержит кавычки, запятые или переносы строк, оборачиваем в кавычки и экранируем внутренние кавычки
    if '"' in field or ',' in field or '\n' in field or '\r' in field:
        field = '"' + field.replace('"', '""') + '"'
    return field


@router.message(Command("start"))
async def cmd_start(message: Message):
    """
    Обработчик команды /start
    Приветствует пользователя и объясняет функциональность бота
    """
    # Проверяем лимит запросов
    if not check_rate_limit(message.from_user.id):
        await message.answer("Вы достигли лимита команд. Попробуйте позже.")
        return
    
    welcome_text = (
        "Привет! Я бот для управления задачами в команде.\n\n"
        "Доступные команды:\n"
        "/start - приветствие\n"
        "/add [текст задачи] - добавить задачу в список\n"
        "/list - показать все задачи\n"
        "/list_csv - получить все задачи в виде CSV файла"
    )
    await message.answer(welcome_text)


@router.message(Command("add"))
async def cmd_add(message: Message):
    """
    Обработчик команды /add
    Добавляет задачу в базу данных
    """
    # Проверяем лимит запросов
    if not check_rate_limit(message.from_user.id):
        await message.answer("Вы достигли лимита команд. Попробуйте позже.")
        return
    
    # Получаем текст после команды более надежно
    command_with_args = message.text.split(maxsplit=1)
    
    if len(command_with_args) < 2:
        await message.answer("Пожалуйста, укажите текст задачи после команды /add\nНапример: /add сделать домашку")
        return
    
    task_text = command_with_args[1].strip()
    
    if not task_text:
        await message.answer("Пожалуйста, укажите текст задачи после команды /add\nНапример: /add сделать домашку")
        return
    
    # Добавляем задачу в базу данных
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.full_name
    
    success = await add_task(task_text, username)
    
    if success:
        await message.answer(f"Задача добавлена: {task_text}")
    else:
        await message.answer("Произошла ошибка при добавлении задачи")


@router.message(Command("list"))
async def cmd_list(message: Message):
    """
    Обработчик команды /list
    Отправляет список всех задач
    """
    # Проверяем лимит запросов
    if not check_rate_limit(message.from_user.id):
        await message.answer("Вы достигли лимита команд. Попробуйте позже.")
        return
    
    tasks = await get_all_tasks()
    
    if not tasks:
        await message.answer("Список задач пуст")
        return
    
    # Формируем текст со списком задач
    tasks_text = "Список задач:\n\n"
    for task in tasks:
        tasks_text += f"• {task['text']} (от @{task['user']}, {task['created_at']})\n"
    
    # Если список слишком длинный, разбиваем его на части
    if len(tasks_text.encode('utf-8')) > 4096:  # Ограничение Telegram
        parts = [tasks_text[i:i+4000] for i in range(0, len(tasks_text), 4000)]
        for part in parts:
            await message.answer(part)
    else:
        await message.answer(tasks_text)


@router.message(Command("list_csv"))
async def cmd_list_csv(message: Message):
    """
    Обработчик команды /list_csv
    Отправляет CSV-файл со всеми задачами
    """
    # Проверяем лимит запросов
    if not check_rate_limit(message.from_user.id):
        await message.answer("Вы достигли лимита команд. Попробуйте позже.")
        return
    
    tasks = await get_all_tasks()
    
    if not tasks:
        await message.answer("Список задач пуст")
        return
    
    # Создаем CSV-файл в памяти
    output = io.StringIO()
    writer = csv.writer(output, delimiter=',', quotechar='"', quoting=csv.QUOTE_MINIMAL)
    
    # Заголовки
    writer.writerow(['ID', 'Текст задачи', 'Пользователь', 'Дата создания'])
    
    # Данные
    for task in tasks:
        writer.writerow([task['id'], task['text'], task['user'], task['created_at']])
    
    # Получаем содержимое CSV
    csv_content = output.getvalue()
    output.close()
    
    # Преобразуем строку в байты и создаем файл
    csv_bytes = csv_content.encode('utf-8-sig')  # UTF-8 с BOM для правильного отображения в Excel
    file = io.BytesIO(csv_bytes)
    file.name = f"tasks_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    await message.answer_document(document=file, caption="Файл с задачами в формате CSV")