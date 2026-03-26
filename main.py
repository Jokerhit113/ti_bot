# main.py
import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiohttp_socks import ProxyConnector
from core.database import init_db
from setting import TOKEN, PROXY_CONFIG
from user_menu.command import command_router

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s"
)
logger = logging.getLogger(__name__)


bot = Bot(token=TOKEN)
dp = Dispatcher()
async def main():
    # 1. Инициализация БД
    await init_db()
    logger.info("🗄️ База данных подключена")

    # 👇 Здесь регистрируй хендлеры:
    dp.include_router(command_router)


    try:
        logger.info("🚀 Запуск polling...")
        await dp.start_polling(bot)

    except KeyboardInterrupt:
        logger.info("🛑 Получен сигнал остановки")

    finally:
        # 🔌 Корректное закрытие соединений
        logger.info("🧹 Завершение работы...")
        await bot.session.close()
        logger.info("✅ Бот остановлен")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("🛑 Бот остановлен")