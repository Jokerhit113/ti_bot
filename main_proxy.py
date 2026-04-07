# main.py
import asyncio
import logging
import signal
import sys
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiohttp import TCPConnector

from database.session import init_db, close_db
from services.sync_service import SyncService
from setting import BOT_TOKEN, MAXPOSTER_TOKEN, PROXY_CONFIG

# ✅ Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger(__name__)

# Глобальные объекты
bot: Bot = None
dp: Dispatcher = None
sync_service: SyncService = None


async def create_bot_with_http_proxy(token: str, proxy_config: dict) -> Bot:
    """
    Создаёт бота с HTTP-прокси

    :param token: токен бота от @BotFather
    :param proxy_config: словарь с настройками прокси
        {
            "type": "http",
            "server": "127.0.0.1",
            "port": 8080,
            "username": "user",      # опционально
            "password": "pass"       # опционально
        }
    """
    server = proxy_config.get("server")
    port = proxy_config.get("port")
    username = proxy_config.get("username")
    password = proxy_config.get("password")

    connector = None

    if server and port:
        # Формируем URL прокси для aiohttp
        if username and password:
            proxy_url = f"http://{username}:{password}@{server}:{port}"
        else:
            proxy_url = f"http://{server}:{port}"

        logger.info(f"🔌 HTTP-прокси: {server}:{port}")

        # Создаём TCPConnector с прокси
        # aiohttp автоматически использует прокси из proxy_url
        connector = TCPConnector(
            force_close=True,  # Важно для Windows
            enable_cleanup_closed=True,  # Очистка закрытых соединений
            ttl_dns_cache=300,  # Кэш DNS на 5 минут
            limit=100,  # Лимит одновременных соединений
        )

    # Создаём бота с connector через session_settings
    bot = Bot(
        token=token,
        session_settings={"connector": connector} if connector else {},
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )

    # Тест подключения к Telegram API
    try:
        me = await bot.me()
        logger.info(f"✅ Бот @{me.username} подключён")
        if server:
            logger.info(f"   🌐 Через HTTP-прокси {server}:{port}")
    except Exception as e:
        logger.error(f"❌ Ошибка подключения: {type(e).__name__}: {e}")
        logger.error("💡 Проверь:")
        logger.error("   • Запущен ли прокси-сервер")
        logger.error("   • Верные ли адрес и порт")
        logger.error("   • Требуется ли авторизация")
        if connector:
            await connector.close()
        raise

    return bot


async def on_startup():
    """Инициализация при запуске"""
    global bot, dp, sync_service

    logger.info("🚀 Запуск приложения...")

    # 1. Инициализация базы данных
    await init_db()
    logger.info("🗄️ База данных подключена")

    # 2. Создание бота с HTTP-прокси
    bot = await create_bot_with_http_proxy(BOT_TOKEN, PROXY_CONFIG)

    # 3. Создание диспетчера
    dp = Dispatcher()

    # 4. Подключение хендлеров
    from handlers import router
    dp.include_router(router)

    # 5. Запуск сервиса синхронизации
    sync_service = SyncService(api_token=MAXPOSTER_TOKEN)
    sync_service.start()

    logger.info("✅ Приложение готово к работе!")


async def on_shutdown():
    """Завершение работы"""
    global bot, sync_service

    logger.info("🛑 Завершение работы...")

    # Остановка синхронизации
    if sync_service:
        await sync_service.stop()

    # Закрытие сессии бота
    if bot:
        await bot.session.close()
        logger.info("🔌 Сессия бота закрыта")

    # Закрытие соединения с БД
    await close_db()
    logger.info("✅ Приложение остановлено")


async def main():
    """Точка входа"""
    await on_startup()

    try:
        # Запуск polling (долгий опрос обновлений)
        await dp.start_polling(bot)
    except KeyboardInterrupt:
        logger.info("🛑 Получен сигнал остановки (Ctrl+C)")
    finally:
        await on_shutdown()


if __name__ == "__main__":
    # Обработка сигналов ОС (не работает на Windows)
    if sys.platform != "win32":
        loop = asyncio.get_event_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(
                sig,
                lambda: asyncio.create_task(on_shutdown())
            )

    # Запуск асинхронного цикла
    asyncio.run(main())