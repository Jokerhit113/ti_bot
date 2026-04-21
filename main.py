# main.py
import asyncio
from datetime import datetime
import logging
import signal
import sys
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from TEST.test_repo import test_router_router
from database.session import init_db, close_db, async_session
from handlers.admin_menu.admin import admin_router
from handlers.car_info.check_notes import check_notes_router
from handlers.car_info.get_all_photo import get_all_photo_router
from handlers.car_info.get_autoteka import get_autoteka_router
from handlers.preparation.await_preparation import await_preparation_router
from handlers.preparation.carwash import carwash_router
from handlers.preparation.china import china_router
from handlers.preparation.photozone import photozone_router, PHOTOGRAPHER_SERVICES, PHOTOGRAPHER_DEFAULT_PRICES
from handlers.admin_menu.statistics_check import statistics_check_router
from handlers.stock.back_menu import back_menu_router
from handlers.core.delete_message import delete_message_router
from handlers.core.main_menu import main_menu_router
from handlers.preparation.preparation_work import preparation_work_router, SERVICE_CATEGORIES
from handlers.car_info.search_to_vin import search_to_vin_router
from handlers.core.statistic import statistic_router
from handlers.stock.stock import stock_router
from handlers.preparation.to_preparation import to_preparation_router
from handlers.preparation.tusk_engine_number import tusk_engine_number_router
from handlers.core.reports_to_work import reports_to_work_router
from services.get_datetime import YEKATERINBURG_TZ, get_datetime
from services.scheduler import SchedulerService
from services.sync_service import SyncService
from setting import BOT_TOKEN, MAXPOSTER_TOKEN, MAIN_ADMIN_ID
from database.repositories.work_repo import WorkRepository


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
scheduler_service: SchedulerService = None  # 🔧 Добавь


async def on_startup():
    """Инициализация при запуске"""
    global bot, dp, sync_service, scheduler_service

    logger.info("🚀 Запуск приложения...")
    logger.info(f"🕐 Системное время: {datetime.now()}")
    logger.info(f"🕐 Екатеринбург: {datetime.now(YEKATERINBURG_TZ)}")
    logger.info(f"🕐 Формат для бота: {await get_datetime()}")


    # 1. Инициализация БД
    await init_db()
    logger.info("🗄️ База данных подключена")

    # Инициализация стоимостей работ
    async with async_session() as session:
        repo = WorkRepository(session)
        await repo.init_work_costs(SERVICE_CATEGORIES)

    async with async_session() as session:
        repo = WorkRepository(session)
        await repo.init_photographer_work_costs(
            PHOTOGRAPHER_SERVICES,
            PHOTOGRAPHER_DEFAULT_PRICES
        )

    # 2. Создаём главного админа если нет
    async with async_session() as session:
        from database.repositories.admin_repo import AdminRepository
        repo = AdminRepository(session)

        main_admin = await repo.get_user_by_id(MAIN_ADMIN_ID)
        if not main_admin:
            await repo.create_user(
                user_id=MAIN_ADMIN_ID,
                username="jokerhit113",  # Твой @username
                first_name="Кирилл",
                last_name="Исламгулов",
                position="Главный администратор",
                is_main_admin=True
            )
            await session.commit()
            logger.info(f"👑 Создан главный админ: ID {MAIN_ADMIN_ID}")

    # 2. Создание бота
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )

    try:
        me = await bot.me()
        logger.info(f"✅ Бот @{me.username} подключён")
    except Exception as e:
        logger.error(f"❌ Ошибка подключения бота: {e}")
        await bot.session.close()
        raise

    # 3. Создание диспетчера с FSM хранилищем
    dp = Dispatcher(storage=MemoryStorage())

    # 4. Подключаем хендлеры
    dp.include_router(admin_router)
    dp.include_router(stock_router)
    dp.include_router(main_menu_router)
    dp.include_router(back_menu_router)
    dp.include_router(search_to_vin_router)
    dp.include_router(statistic_router)
    dp.include_router(delete_message_router)
    dp.include_router(tusk_engine_number_router)
    dp.include_router(to_preparation_router)
    dp.include_router(preparation_work_router)
    dp.include_router(await_preparation_router)
    dp.include_router(carwash_router)
    dp.include_router(check_notes_router)
    dp.include_router(statistics_check_router)
    dp.include_router(get_autoteka_router)
    dp.include_router(get_all_photo_router)
    dp.include_router(china_router)
    dp.include_router(photozone_router)
    dp.include_router(reports_to_work_router)


    dp.include_router(test_router_router)


    # 5. Запуск синхронизации
    sync_service = SyncService(api_token=MAXPOSTER_TOKEN)
    sync_service.start()

    # 🔧 6. Запуск планировщика отчётов
    scheduler_service = SchedulerService(bot)
    scheduler_service.start()

    logger.info("✅ Приложение готово к работе!")


async def on_shutdown():
    """Завершение работы"""
    global bot, sync_service, scheduler_service  # 🔧 Добавь

    logger.info("🛑 Завершение работы...")

    if sync_service:
        await sync_service.stop()

    if scheduler_service:
        await scheduler_service.stop()

    if bot:
        await bot.session.close()
        logger.info("🔌 Сессия бота закрыта")

    await close_db()
    logger.info("✅ Приложение остановлено")


async def main():
    """Точка входа"""
    await on_startup()

    try:
        await dp.start_polling(bot)
    except KeyboardInterrupt:
        logger.info("🛑 Получен сигнал остановки (Ctrl+C)")
    finally:
        await on_shutdown()


if __name__ == "__main__":  # ✅ __name__ вместо name
    # 🪟 На Windows signal handlers не работают — используем try/except
    if sys.platform != "win32":
        loop = asyncio.get_event_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(
                sig,
                lambda: asyncio.create_task(on_shutdown())
            )

    # Запуск с обработкой ошибок
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        # ✅ Подавляем ошибку при выходе
        logger.info("👋 Бот остановлен")
    except Exception as e:
        logger.error(f"❌ Ошибка запуска: {e}")
    finally:
        # Гарантированная очистка ресурсов
        if bot:
            asyncio.run(bot.session.close())