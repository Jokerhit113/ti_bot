# services/maxposter_api.py
import aiohttp
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class VehicleInfo:
    """Модель данных об автомобиле"""
    brand: str
    model: str
    vin: str
    year: int
    status: str
    price: Optional[int] = None
    vehicle_id: Optional[int] = None
    acquisition_date: Optional[str] = None
    raw_data: Optional[Dict[str, Any]] = None


def _parse_vehicle_status(vehicle: Dict[str, Any]) -> str:
    """Парсит статус автомобиля из ответа API"""
    statuses = vehicle.get('statuses') or {}

    # 🔧 Ремонт
    in_repair = statuses.get('inRepair')
    if in_repair is True:
        return "🔧 Ремонт"
    if isinstance(in_repair, dict) and in_repair.get('isActive'):
        return "🔧 Ремонт"

    # ⚙️ Подготовка
    for field in ['inPresalePreparation', 'preparation', 'inPreparation']:
        val = statuses.get(field)
        if val is True:
            return "⚙️ Подготовка"
        if isinstance(val, dict) and val.get('isActive'):
            return "⚙️ Подготовка"

    # 🔒 Резерв
    in_reserve = statuses.get('inReserve')
    if in_reserve is True:
        return "🔒 Резерв"
    if isinstance(in_reserve, dict) and in_reserve.get('isActive'):
        return "🔒 Резерв"

    # ❌ Архив / Продан
    if statuses.get('isArchived') is True or statuses.get('isSold') is True:
        return "❌ Архив"

    # ✅ В продаже
    if vehicle.get('isInSale') is True:
        return "✅ В продаже"
    if vehicle.get('availability') in ['available', 'in_stock', 'active', 'on_stock']:
        return "✅ В продаже"
    if statuses.get('inSale') is True:
        return "✅ В продаже"

    # Если нет статусов, но есть цена — считаем "В продаже"
    if not any(statuses.values()) and vehicle.get('price') and vehicle['price'] > 0:
        return "✅ В продаже"

    # ❓ Неизвестный статус
    active_statuses = [k for k, v in statuses.items() if v]
    if active_statuses:
        return f"❓ Другое ({', '.join(active_statuses)})"

    return "❓ Статус не определён"


class MaxPosterAPI:
    """Асинхронный клиент для API МАХ Poster"""

    BASE_URL = "https://api.maxposter.ru/partners-api"

    def __init__(self, auth_token: str):
        if not auth_token:
            raise ValueError("auth_token не может быть пустым")
        self.auth_header = f"Basic {auth_token.strip()}"
        self._session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        """Ленивое создание HTTP-сессии"""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                headers={
                    "Authorization": self.auth_header,
                    "Content-Type": "application/json"
                },
                timeout=aiohttp.ClientTimeout(total=45)
            )
        return self._session

    async def get_vehicles_from_stock(
            self,
            limit: int = 50,
            offset: int = 0,
            status: str = "all",
            date_from: Optional[datetime] = None,
            date_to: Optional[datetime] = None,
            return_raw: bool = False
    ) -> List[VehicleInfo]:
        """
        Получение списка автомобилей со склада

        :param limit: Количество записей (макс. 100)
        :param offset: смещение для пагинации
        :param status: 'all' | 'active' | 'archive'
        :param date_from: фильтр по дате поступления
        :param date_to: фильтр по дате поступления
        :param return_raw: если True — сохраняет сырые данные в raw_data
        """
        session = await self._get_session()
        url = f"{self.BASE_URL}/vehicles/{status}"

        # Даты по умолчанию
        if date_from is None:
            date_from = datetime.now() - timedelta(days=700)
        if date_to is None:
            date_to = datetime.now()

        payload = {
            "limit": min(limit, 100),
            "offset": offset,
            "filters": [
                {
                    "fields": "acquisitionDate",
                    "type": "between",
                    "value": [
                        date_from.isoformat(),
                        date_to.isoformat()
                    ]
                }
            ],
            "orders": ["-acquisitionDate"]
        }

        logger.info(f"📡 Запрос: {url} | limit={limit}, offset={offset}")

        try:
            async with session.post(url, json=payload) as response:
                response_text = await response.text()

                if response.status != 200:
                    logger.error(f"❌ API Error {response.status}: {response_text[:300]}")
                    return []

                data = await response.json()
                vehicles_raw = data.get('data', {}).get('vehicles', [])

                logger.info(f"✅ Получено {len(vehicles_raw)} записей")

                result = []
                for v in vehicles_raw:
                    status_text = _parse_vehicle_status(v)

                    vehicle_info = VehicleInfo(
                        brand=v.get('brand', {}).get('name', 'Не указано'),
                        model=v.get('model', {}).get('name', 'Не указано'),
                        vin=v.get('vin', 'Не указан'),
                        year=v.get('year', 0),
                        status=status_text,
                        price=v.get('price'),
                        vehicle_id=v.get('id'),
                        acquisition_date=v.get('acquisitionDate'),
                        raw_data=v if return_raw else None
                    )
                    result.append(vehicle_info)

                return result

        except aiohttp.ClientError as e:
            logger.error(f"🌐 Network error: {e}")
            return []
        except Exception as e:
            logger.error(f"💥 Error: {type(e).__name__}: {e}", exc_info=True)
            return []

    async def close(self):
        """Закрытие сессии"""
        if self._session and not self._session.closed:
            await self._session.close()
            logger.info("🔌 Сессия закрыта")