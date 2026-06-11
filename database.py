import json
import os
import logging
from typing import Dict, List, Optional

logger = logging.getLogger("birthday_bot.database")

DB_FILE = "birthdays.json"


def load_db() -> Dict:
    """
    Загружает базу данных из локального JSON-файла.
    Если файл не существует или поврежден, возвращает пустую структуру.
    """
    if not os.path.exists(DB_FILE):
        return {"guilds": {}, "birthdays": []}
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Ошибка при чтении локальной базы данных {DB_FILE}: {e}")
        return {"guilds": {}, "birthdays": []}


def save_db(data: Dict) -> bool:
    """
    Сохраняет структуру в локальный JSON-файл.
    """
    try:
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        return True
    except Exception as e:
        logger.error(f"Ошибка при сохранении локальной базы данных {DB_FILE}: {e}")
        return False


def get_guild_config(guild_id: str) -> Optional[Dict]:
    """
    Получить конфигурацию сервера (ID канала для поздравлений).
    """
    db = load_db()
    guilds = db.get("guilds", {})
    config = guilds.get(str(guild_id))
    if config:
        return {
            "guild_id": str(guild_id),
            "congrats_channel_id": config.get("congrats_channel_id"),
            "guild_name": config.get("guild_name")
        }
    return None


def set_guild_config(guild_id: str, channel_id: str, guild_name: Optional[str] = None) -> bool:
    """
    Создать или обновить конфигурацию сервера.
    """
    db = load_db()
    if "guilds" not in db:
        db["guilds"] = {}
    
    # Сохраняем имя сервера, если оно передано, или сохраняем старое, если оно было
    existing = db["guilds"].get(str(guild_id), {})
    db["guilds"][str(guild_id)] = {
        "congrats_channel_id": str(channel_id),
        "guild_name": guild_name or existing.get("guild_name")
    }
    return save_db(db)


def get_user_birthday(user_id: str, guild_id: str) -> Optional[Dict]:
    """
    Получить день рождения конкретного пользователя на сервере.
    """
    db = load_db()
    birthdays = db.get("birthdays", [])
    for b in birthdays:
        if b.get("user_id") == str(user_id) and b.get("guild_id") == str(guild_id):
            return b
    return None


def set_user_birthday(
    user_id: str, 
    guild_id: str, 
    day: int, 
    month: int, 
    year: Optional[int] = None,
    username: Optional[str] = None,
    guild_name: Optional[str] = None
) -> bool:
    """
    Сохранить или обновить день рождения пользователя на сервере с кэшированием имен.
    """
    db = load_db()
    if "birthdays" not in db:
        db["birthdays"] = []
    
    birthdays = db["birthdays"]
    updated = False
    
    # Ищем существующую запись для обновления
    for b in birthdays:
        if b.get("user_id") == str(user_id) and b.get("guild_id") == str(guild_id):
            b["birth_day"] = day
            b["birth_month"] = month
            b["birth_year"] = year
            if username:
                b["username"] = username
            if guild_name:
                b["guild_name"] = guild_name
            updated = True
            break
            
    # Если записи не было, добавляем новую
    if not updated:
        birthdays.append({
            "user_id": str(user_id),
            "guild_id": str(guild_id),
            "birth_day": day,
            "birth_month": month,
            "birth_year": year,
            "username": username,
            "guild_name": guild_name
        })
        
    db["birthdays"] = birthdays
    return save_db(db)


def remove_user_birthday(user_id: str, guild_id: str) -> bool:
    """
    Удалить день рождения пользователя из базы данных сервера.
    """
    db = load_db()
    birthdays = db.get("birthdays", [])
    
    initial_len = len(birthdays)
    new_birthdays = [
        b for b in birthdays 
        if not (b.get("user_id") == str(user_id) and b.get("guild_id") == str(guild_id))
    ]
    
    if len(new_birthdays) == initial_len:
        return False  # Ничего не удалено
        
    db["birthdays"] = new_birthdays
    return save_db(db)


def get_birthdays_by_guild(guild_id: str) -> List[Dict]:
    """
    Получить список всех дней рождения на сервере.
    """
    db = load_db()
    birthdays = db.get("birthdays", [])
    return [b for b in birthdays if b.get("guild_id") == str(guild_id)]


def get_todays_birthdays(day: int, month: int) -> List[Dict]:
    """
    Получить список дней рождения на текущий день по всем серверам.
    """
    db = load_db()
    birthdays = db.get("birthdays", [])
    return [
        b for b in birthdays 
        if b.get("birth_day") == day and b.get("birth_month") == month
    ]
