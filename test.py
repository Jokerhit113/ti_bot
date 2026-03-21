# services/maxposter_api.py
import aiohttp
from datetime import datetime, timedelta
from typing import Optional, List
from dataclasses import dataclass


@dataclass
class VehicleInfo:
    """Модель для хранения данных об автомобиле"""
    brand: str
    model: str
    vin: str
    year: int
    status: str  # "В продаже", "Ремонт", "Подготовка"
    price: Optional[int] = None
    vehicle_id: Optional[int] = None


class MaxPosterAPI:
    BASE_URL = "https://api.maxposter.ru/partners-api"

    def __init__(self, auth_token: str):
        self.auth_header = f"Basic {auth_token}"
        self._session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        """Ленивое создание сессии"""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                headers={
                    "Authorization": self.auth_header,
                    "Content-Type": "application/json"
                },
                timeout=aiohttp.ClientTimeout(total=30)
            )
        return self._session

    async def get_vehicles_from_stock(
            self,
            limit: int = 50,
            offset: int = 0,
            status: str = "all",  # "all", "active", "archive"
            date_from: Optional[datetime] = None,
            date_to: Optional[datetime] = None
    ) -> List[VehicleInfo]:
        """
        Получение списка автомобилей со склада

        :param status: 'all' | 'active' | 'archive'
        :param date_from: фильтр по дате поступления (опционально)
        :param date_to: фильтр по дате поступления (опционально)
        """
        session = await self._get_session()

        # Формируем URL без лишних пробелов!
        url = f"{self.BASE_URL}/vehicles/{status}"

        # Дефолтные даты: последние 30 дней
        if date_from is None:
            date_from = datetime.now() - timedelta(days=30)
        if date_to is None:
            date_to = datetime.now()

        # Тело запроса
        payload = {
            "limit": min(limit, 100),  # API лимит: 100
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
            "orders": ["-acquisitionDate"]  # Сначала новые
        }

        try:
            async with session.post(url, json=payload) as response:
                if response.status == 200:
                    data = await response.json()
                    vehicles_raw = data.get('data', {}).get('vehicles', [])

                    result = []
                    for v in vehicles_raw:
                        # Определяем статус автомобиля
                        status_text = self._parse_vehicle_status(v)

                        result.append(VehicleInfo(
                            brand=v.get('brand', {}).get('name', 'Не указано'),
                            model=v.get('model', {}).get('name', 'Не указано'),
                            vin=v.get('vin', 'Не указан'),
                            year=v.get('year', 0),
                            status=status_text,
                            price=v.get('price'),
                            vehicle_id=v.get('id')
                        ))
                    return result
                else:
                    error_text = await response.text()
                    print(f"API Error {response.status}: {error_text}")
                    return []

        except aiohttp.ClientError as e:
            print(f"Network error: {e}")
            return []

    def _parse_vehicle_status(self, vehicle: dict) -> str:
        """
        Парсит статус автомобиля из ответа API.
        Возвращает: "В продаже", "Ремонт", "Подготовка" или "Другое"
        """
        statuses = vehicle.get('statuses', {})

        # Проверка статусов в порядке приоритета
        if statuses.get('inRepair', {}).get('isActive'):
            return "🔧 Ремонт"
        if statuses.get('inPresalePreparation', {}).get('isActive'):
            return "⚙️ Подготовка"
        if vehicle.get('isInSale') or vehicle.get('availability') == 'available':
            return "✅ В продаже"
        if statuses.get('inReserve', {}).get('isActive'):
            return "🔒 Резерв"

        return "❓ Другое"

    async def close(self):
        """Закрытие сессии"""
        if self._session and not self._session.closed:
            await self._session.close()