# test_stock.py
import asyncio
import logging
from setting import MAXPOSTER_TOKEN
from TEST.maxposter_api import MaxPosterAPI, VehicleInfo

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger(__name__)


async def test_get_vehicles():
    """Тест получения ВСЕХ авто со всеми полями"""
    logger.info("🚀 Запуск теста с полным набором полей")

    if not MAXPOSTER_TOKEN or MAXPOSTER_TOKEN == "your_basic_auth_token_here":
        logger.error("❌ Токен не настроен! Укажи реальный токен в setting.py")
        return []

    api = MaxPosterAPI(auth_token=MAXPOSTER_TOKEN)

    try:
        vehicles: list[VehicleInfo] = await api.get_vehicles_from_stock(
            status="active",
            max_vehicles=None,
            return_raw=False  # True если нужны сырые данные для отладки
        )

        logger.info(f"✅ Загружено: {len(vehicles)} автомобилей")

        if not vehicles:
            print("\n⚠️ Список пуст")
            return []

        # 📊 Статистика
        status_counts = {}
        is_in_sale_counts = {}
        for v in vehicles:
            status_counts[v.status] = status_counts.get(v.status, 0) + 1

        print(f"\n{'=' * 80}")
        print(f"📊 СТАТИСТИКА ПО СТАТУСАМ")
        print(f"{'=' * 80}")
        for sale, count in sorted(is_in_sale_counts.items(), key=lambda x: -x[1]):
            percentage = (count / len(vehicles)) * 100
            print(f'   {sale}: {count} ({percentage:.1f}%)')

        # for status, count in sorted(status_counts.items(), key=lambda x: -x[1]):
        #     percentage = (count / len(vehicles)) * 100
        #     print(f"   {status}: {count} ({percentage:.1f}%)")

        # 🚗 Полный список со всеми полями
        print(f"\n{'=' * 80}")
        print(f"🚗 СПИСОК АВТОМОБИЛЕЙ ({len(vehicles)})")
        print(f"{'=' * 80}")

        for i, v in enumerate(vehicles, 1):
            if v.contract_type == "trade_in_new":
                contract_type = ("Trade-In на новую\n"
                                 "ИП Антонов")
            elif v.contract_type == "trade_in_used":
                contract_type = ("Trade-In с пробегом\n"
                                 "ИП Маврин")
            elif v.contract_type == "buyout":
                contract_type = ("Выкуп\n"
                                 "ИП Маврин")
            elif v.contract_type == "commission":
                contract_type = ("Комиссия\n"
                                 "ИП Антонов")
            elif v.contract_type == "own":
                contract_type = ("Собственный парк\n"
                                 "ООО Автовек")
            else:
                contract_type = "Не указан"

            print(f"\n{'─' * 80}")
            print(f"{i}. {v.brand} {v.model} ({v.year})")
            print(f"{'─' * 80}")
            print(f"   🚗 VIN:           {v.vin}")
            print(f"   📏 Пробег:        {v.mileage:,} км" if v.mileage else "   📏 Пробег:        Не указан")
            print(f"   💰 Цена:          {v.price:,} ₽" if v.price else "   💰 Цена:          Не указана")
            print(f"   🏷️ Статус:         {v.status}")
            print(f"   ✅ В продаже:     {'Да' if v.is_in_sale else 'Нет'}")
            print(f"   📄 Контракт:      {contract_type}")
            print(f"   📍 Источник:      {v.source}")
            print(f"   📅 Поступление:   {v.acquisition_date[:10] if v.acquisition_date else 'Не указано'}")
            print(f"   ⏱️ На складе:      {v.days_on_stock} дн.")
            print(f"   📝 Заметки:       {v.notice}" if len(
                v.notice) else f"   📝 Заметки:       {v.notice}" if v.notice else "   📝 Заметки:       Нет")
            print(f"   📸 Фото:          {v.first_photo if v.first_photo else 'Нет'}")
            print(f"   🔧 ID в API:      {v.vehicle_id}")
            try:
                print(f"   🏷️ Теги:           {', '.join(v.tags) if v.tags else 'Нет'}")
            except TypeError as e:
                print(f"Ошибка с тэгами {e}")

        return vehicles

    except Exception as e:
        logger.error(f"❌ Ошибка: {type(e).__name__}: {e}", exc_info=True)
        return []

    finally:
        await api.close()


if __name__ == "__main__":
    asyncio.run(test_get_vehicles())