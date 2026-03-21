# test_stock.py
import asyncio
import logging

from TEST.maxposter_api import MaxPosterAPI, VehicleInfo
from setting import MAXPOSTER_TOKEN


# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger(__name__)


async def test_get_vehicles():
    """Тест получения списка авто со склада"""
    logger.info("🚀 Запуск теста")

    # Проверка токена
    if not MAXPOSTER_TOKEN or MAXPOSTER_TOKEN == "your_basic_auth_token_here":
        logger.error("❌ Токен не настроен! Укажи реальный токен в setting.py")
        return []

    api = MaxPosterAPI(auth_token=MAXPOSTER_TOKEN)

    try:
        vehicles: list[VehicleInfo] = await api.get_vehicles_from_stock(
            limit=200,
            offset=0,
            status="all"
        )

        logger.info(f"✅ Обработано: {len(vehicles)} автомобилей")

        if not vehicles:
            print("\n⚠️ Список пуст. Проверь:")
            print("   • Токен и права доступа")
            print("   • Наличие авто за выбранный период")
            print("   • Фильтры API")
            return []

        # Статистика по статусам
        status_counts = {}
        for v in vehicles:
            status_counts[v.status] = status_counts.get(v.status, 0) + 1

        print(f"\n📊 Статистика по статусам:")
        for status, count in sorted(status_counts.items(), key=lambda x: -x[1]):
            print(f"   {status}: {count}")

        # Вывод списка
        print(f"\n🚗 Автомобили ({len(vehicles)}):")
        print("─" * 70)

        for i, v in enumerate(vehicles, 1):
            price_str = f"{v.price:,} ₽" if v.price else "Цена не указана"
            print(f"\n{i}. {v.brand} {v.model} ({v.year})")
            print(f"   VIN:    {v.vin}")
            print(f"   Статус: {v.status}")
            print(f"   Цена:   {price_str}")
            if v.acquisition_date:
                print(f"   Поступление: {v.acquisition_date[:10]}")

        return vehicles

    except Exception as e:
        logger.error(f"❌ Ошибка: {type(e).__name__}: {e}", exc_info=True)
        return []

    finally:
        await api.close()


if __name__ == "__main__":
    asyncio.run(test_get_vehicles())