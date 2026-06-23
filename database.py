import aiosqlite
import sqlite3
from datetime import datetime
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATABASE_NAME = "tasks.db"


async def init_db():
    """
    Инициализирует базу данных и создает таблицу задач, если она не существует
    """
    try:
        async with aiosqlite.connect(DATABASE_NAME) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL,
                    user TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            await db.commit()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        raise


async def add_task(text: str, user: str):
    """
    Добавляет новую задачу в базу данных
    
    Args:
        text (str): Текст задачи
        user (str): Имя пользователя, который добавил задачу
    
    Returns:
        bool: True если задача успешно добавлена, иначе False
    """
    try:
        async with aiosqlite.connect(DATABASE_NAME) as db:
            await db.execute(
                "INSERT INTO tasks (text, user, created_at) VALUES (?, ?, ?)",
                (text, user, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            )
            await db.commit()
        logger.info(f"Task added successfully: {text[:50]}...")
        return True
    except Exception as e:
        logger.error(f"Error adding task: {e}")
        return False


async def get_all_tasks():
    """
    Возвращает все задачи из базы данных
    
    Returns:
        list: Список задач в формате {'id': ..., 'text': ..., 'user': ..., 'created_at': ...}
    """
    try:
        async with aiosqlite.connect(DATABASE_NAME) as db:
            # Устанавливаем row_factory для получения результатов в виде словаря
            db.row_factory = aiosqlite.Row
            
            cursor = await db.execute("SELECT id, text, user, created_at FROM tasks ORDER BY id")
            rows = await cursor.fetchall()
            
            # Преобразуем результаты в список словарей
            tasks = []
            for row in rows:
                tasks.append({
                    'id': row['id'],
                    'text': row['text'],
                    'user': row['user'],
                    'created_at': row['created_at']
                })
                
            logger.info(f"Fetched {len(tasks)} tasks from database")
            return tasks
    except Exception as e:
        logger.error(f"Error fetching tasks: {e}")
        return []