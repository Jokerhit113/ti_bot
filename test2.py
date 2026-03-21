# test_stock.py
import asyncio
import logging
from setting import MAXPOSTER_TOKEN
from test import MaxPosterAPI, VehicleInfo

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger(__name__)


async def test_get_vehicles():
    """Тест получения списка авто"""
    logger.info("🚀 Запуск теста get_vehicles_from_stock")

    api = MaxPosterAPI(auth_token=MAXPOSTER_TOKEN)

    try:
        vehicles: list[VehicleInfo] = await api.get_vehicles_from_stock(
            limit=130,
            status="all"
        )

        logger.info(f"✅ Получено {len(vehicles)} автомобилей")

        for i, v in enumerate(vehicles, 1):
            print(f"\n{i}. {v.brand} {v.model} ({v.year})")
            print(f"   VIN: {v.vin}")
            print(f"   Статус: {v.status}")
            print(f"   Цена: {v.price:,} ₽" if v.price else "   Цена: не указана")

        return vehicles

    except Exception as e:
        logger.error(f"❌ Ошибка: {e}", exc_info=True)
        return []

    finally:
        await api.close()
        logger.info("🔌 Сессия API закрыта")


if __name__ == "__main__":
    asyncio.run(test_get_vehicles())