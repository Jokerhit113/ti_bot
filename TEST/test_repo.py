# TEST/test_repo.py
import asyncio
import logging
from setting import MAXPOSTER_TOKEN, DATABASE_URL
from database.session import init_db, async_session, close_db  # ✅ Добавил close_db
from database.repositories.vehicle_repo import VehicleRepository
from services.maxposter_api import MaxPosterAPI

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-8s | %(message)s")
logger = logging.getLogger(__name__)


async def test_repo():
    """Тест репозитория"""
    await init_db()
    logger.info("🗄️ БД инициализирована")

    api = MaxPosterAPI(auth_token=MAXPOSTER_TOKEN)

    try:
        # Получаем 5 авто из API
        vehicles = await api.get_vehicles_from_stock(max_vehicles=5)
        logger.info(f"📦 Получено {len(vehicles)} авто из API")

        # ✅ Сохраняем в БД с правильным управлением сессией
        async with async_session() as session:
            repo = VehicleRepository(session)

            for v in vehicles:
                db_v = await repo.upsert_vehicle(v)
                logger.info(f"   ✓ {db_v.brand} {db_v.model} ({db_v.vin})")

            await session.commit()
            await session.close()  # ✅ Явно закрываем сессию

        # Получаем статистику
        async with async_session() as session:
            repo = VehicleRepository(session)
            stats = await repo.get_sync_stats()

            print(f"\n📊 Статистика БД:")
            print(f"   Всего: {stats['total_vehicles']}")
            print(f"   В продаже: {stats['in_sale']}")
            print(f"   Последняя синхронизация: {stats['last_sync']}")

            await session.close()  # ✅ Явно закрываем сессию

    finally:
        await api.close()
        await close_db()  # ✅ Закрываем движок БД


if __name__ == "__main__":
    asyncio.run(test_repo())