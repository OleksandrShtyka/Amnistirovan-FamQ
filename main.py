import os
import sys
import logging
import discord
from discord.ext import commands
from dotenv import load_dotenv

# Загрузка переменных окружения из .env
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("bot.log", encoding="utf-8")
    ]
)
logger = logging.getLogger("birthday_bot")

# Проверка наличия обязательных переменных
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")

if not DISCORD_TOKEN:
    logger.critical("Переменная окружения DISCORD_TOKEN не найдена в файле .env!")
    sys.exit(1)


class BirthdayBot(commands.Bot):
    def __init__(self):
        # Настройка интентов.
        # members - критически важен для отслеживания ушедших участников.
        # guilds - нужен для работы с серверами.
        intents = discord.Intents.default()
        intents.members = True
        intents.guilds = True
        intents.message_content = True  # На всякий случай, если понадобятся обычные команды

        # Инициализируем бота без префикса (используем только слеш-команды)
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        logger.info("Инициализация бота...")
        try:
            # Загружаем ког с днем рождения
            await self.load_extension("cogs.birthday_cog")
            logger.info("Ког birthday_cog успешно загружен.")
        except Exception as e:
            logger.error(f"Не удалось загрузить ког birthday_cog: {e}")
            raise e

        # Синхронизация слеш-команд
        try:
            logger.info("Синхронизация слеш-команд...")
            synced = await self.tree.sync()
            logger.info(f"Успешно синхронизировано {len(synced)} слеш-команд глобально.")
        except Exception as e:
            logger.error(f"Не удалось синхронизировать команды: {e}")

    async def on_ready(self):
        logger.info(f"Бот успешно запущен! Авторизован как: {self.user.name} (ID: {self.user.id})")
        logger.info(f"Бот подключен к {len(self.guilds)} серверам.")


def main():
    bot = BirthdayBot()
    try:
        bot.run(DISCORD_TOKEN)
    except Exception as e:
        logger.critical(f"Ошибка при запуске бота: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
