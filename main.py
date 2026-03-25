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


async def create_bot_with_proxy(token: str, proxy: dict) -> tuple[Bot, ProxyConnector]:
    """
    Создаёт бота с настройками прокси
    :param token:
    :param proxy: dict с ключами: host, port, login, password
    """
    # Формируем URL прокси
    auth = ""
    if proxy.get("login") and proxy.get("password"):
        auth = f"{proxy['login']}:{proxy['password']}@"

    proxy_url = f"socks5://{auth}{proxy['host']}:{proxy['port']}"

    # Создаём коннектор
    connector = ProxyConnector.from_url(proxy_url)

    # Создаём бота с кастомным коннектором
    bot = Bot(
        token=token,
        session_settings={"connector": connector},
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )

    # 🔍 Тест соединения с Telegram
    try:
        me = await bot.me()
        logger.info(f"✅ Бот @{me.username} подключён через прокси")
    except Exception as e:
        logger.error(f"❌ Ошибка подключения через прокси: {e}")
        await connector.close()
        raise

    return bot, connector


async def main():
    # 1. Инициализация БД
    await init_db()
    logger.info("🗄️ База данных подключена")

    # 2. Создаём бота с прокси
    bot, connector = await create_bot_with_proxy(
        token=TOKEN,
        proxy=PROXY_CONFIG
    )

    # 3. Инициализация диспетчера
    dp = Dispatcher()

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
        await bot.session.close()  # Закрывает и connector тоже
        await connector.close()  # На всякий случай явно
        logger.info("✅ Бот остановлен")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("🛑 Бот остановлен")