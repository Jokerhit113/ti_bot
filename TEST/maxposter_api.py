# services/maxposter_api.py
import aiohttp
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class VehicleInfo:
    """
    Полная модель данных об автомобиле из МАХ Poster
    Все поля из ТЗ
    """
    # 🚗 Основные данные
    brand: str = "Не указано"  # Марка
    model: str = "Не указано"  # Модель
    year: int = 0  # Год выпуска
    mileage: int = 0  # Пробег
    vin: str = "Не указан"  # VIN-код


    # 📋 Дополнительная информация
    source: str = "Не указан"  # Источник поступления
    notice: str = ""  # Заметки (текст)
    status: str = "Не определён"  # Статус на складе
    contract_type: str = "Не указан"  # Тип контракта

    # 📅 Даты и сроки
    acquisition_date: Optional[str] = None  # Дата приобретения
    days_on_stock: int = 0  # Дней на складе

    # 💰 Продажа
    price: Optional[int] = None  # Цена
    is_in_sale: bool = False  # Авто "в продаже" (isInSale)

    # # 🏷️ Мета-данные
    photos: List[str] = field(default_factory=list)  # Все фото
    first_photo: Optional[str] = None  # Только первая фотография
    tags: List[str] = field(default_factory=list)  # Теги объявления

    # 🔧 Системные поля
    vehicle_id: Optional[int] = None
    raw_data: Optional[Dict[str, Any]] = None  # Сырые данные для отладки


class MaxPosterAPI:
    """Асинхронный клиент для API МАХ Poster"""

    BASE_URL = "https://api.maxposter.ru/partners-api"
    MAX_LIMIT = 100  # Максимальный лимит за один запрос по API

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

    async def _fetch_vehicles_page(
            self,
            limit: int,
            offset: int,
            status: str,
            date_from: datetime,
            date_to: datetime
    ) -> List[Dict[str, Any]]:
        """Получает одну страницу данных от API"""
        session = await self._get_session()
        url = f"{self.BASE_URL}/vehicles/{status}"

        payload = {
            "limit": limit,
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

        async with session.post(url, json=payload) as response:
            if response.status != 200:
                error_text = await response.text()
                logger.error(f"❌ API Error {response.status}: {error_text[:300]}")
                return []

            data = await response.json()
            return data.get('data', {}).get('vehicles', [])

    async def get_vehicles_from_stock(
            self,
            status: str = "active",
            date_from: Optional[datetime] = None,
            date_to: Optional[datetime] = None,
            max_vehicles: Optional[int] = None,
            return_raw: bool = False
    ) -> List[VehicleInfo]:
        """
        Получение ВСЕХ автомобилей со склада с автоматической пагинацией

        :param status: 'all' | 'active' | 'archive'
        :param date_from: фильтр по дате поступления
        :param date_to: фильтр по дате поступления
        :param max_vehicles: максимальное количество авто (None = все)
        :param return_raw: если True — сохраняет сырые данные в raw_data
        """
        if date_from is None:
            date_from = datetime.now() - timedelta(days=1000)  # Увеличил до года
        if date_to is None:
            date_to = datetime.now()

        all_vehicles_raw = []
        offset = 0
        page = 0

        logger.info(f"📡 Начало загрузки авто | status={status}")

        while True:
            page += 1
            logger.info(f"📄 Загрузка страницы #{page} (offset={offset})")

            vehicles_page = await self._fetch_vehicles_page(
                limit=self.MAX_LIMIT,
                offset=offset,
                status=status,
                date_from=date_from,
                date_to=date_to
            )

            if not vehicles_page:
                logger.info(f"✅ Загрузка завершена. Пустая страница #{page}")
                break

            all_vehicles_raw.extend(vehicles_page)
            logger.info(f"   +{len(vehicles_page)} авто (всего: {len(all_vehicles_raw)})")

            if len(vehicles_page) < self.MAX_LIMIT:
                logger.info(f"✅ Загрузка завершена. Последняя страница #{page}")
                break

            if max_vehicles and len(all_vehicles_raw) >= max_vehicles:
                logger.info(f"✅ Достигнут лимит max_vehicles={max_vehicles}")
                all_vehicles_raw = all_vehicles_raw[:max_vehicles]
                break

            offset += self.MAX_LIMIT

        logger.info(f"🎯 Всего загружено: {len(all_vehicles_raw)} автомобилей")

        # Парсим в VehicleInfo
        result = []
        for v in all_vehicles_raw:
            vehicle_info = self._parse_vehicle_data(v, return_raw=return_raw)
            result.append(vehicle_info)

        return result

    def _parse_vehicle_data(self, vehicle: Dict[str, Any], return_raw: bool = False) -> VehicleInfo:
        """
        Парсит все поля автомобиля из ответа API

        :param vehicle: сырые данные автомобиля от API
        :param return_raw: сохранять ли сырые данные
        :return: VehicleInfo со всеми заполненными полями
        """
        # 🚗 Основные данные
        brand = vehicle.get('brand', {}).get('name', 'Не указано')
        model = vehicle.get('model', {}).get('name', 'Не указано')
        year = vehicle.get('year', 0)
        mileage = vehicle.get('mileage', 0)
        vin = vehicle.get('vin', 'Не указан')


        # 📋 Источник поступления
        source = vehicle.get('leadSource', {}).get('name', 'Не указан')

        # 📝 Заметки
        notice = vehicle.get('noticePlain', '') or vehicle.get('notice', '') or 'Не прописаны'

        # 🏷️ Статус на складе
        status = self._parse_vehicle_status(vehicle)

        # 📄 Тип контракта
        contract_type = vehicle.get('acquisitionSource', 'Не указан')

        # 📅 Дата приобретения
        acquisition_date = vehicle.get('acquisitionDate', 'Не указана')

        # ⏱️ Дней на складе (вычисляем)
        days_on_stock = vehicle.get('daysInStock', 0)

        # 💰 Цена и продажа
        price = vehicle.get('price')
        is_in_sale = vehicle.get('isInSale', False)

        # 🏷️ Теги объявления — 🔧 ИСПРАВЛЕНО под документацию API
        tags_raw = vehicle.get('tags', []) or []
        tags = []
        for tag in tags_raw:
            if isinstance(tag, dict):
                # Извлекаем name из объекта VehicleTag
                tag_name = tag.get('name')
                if tag_name:
                    tags.append(str(tag_name))
            else:
                # Если вдруг придёт строка
                tags.append(str(tag))

        # 📸 Фотографии
        photos = vehicle.get('photos', []) or []
        if not photos:
            photos = vehicle.get('images', []) or []

        # Извлекаем URL первой фотографии
        first_photo = None
        if photos:
            if isinstance(photos[0], dict):
                first_photo = photos[0].get('url') or photos[0].get('imageUrl')
            else:
                first_photo = photos[0]

        # 🔧 Системные поля
        vehicle_id = vehicle.get('id')

        return VehicleInfo(
            brand=brand,
            model=model,
            year=year,
            mileage=mileage,
            vin=vin,
            source=source,
            notice=notice,
            status=status,
            contract_type=contract_type,
            acquisition_date=acquisition_date,
            days_on_stock=days_on_stock,
            price=price,
            is_in_sale=is_in_sale,
            tags=tags,
            photos=photos,
            first_photo=first_photo,
            vehicle_id=vehicle_id,
            raw_data=vehicle if return_raw else None
        )



    def _parse_vehicle_status(self, vehicle: Dict[str, Any]) -> str:
        """
        Парсит статус автомобиля из ответа API
        """
        statuses = vehicle.get('statuses') or {}

        # Подготовка контента
        in_content = statuses.get('inContent')
        if in_content is True:
            return "Подготовка контента"
        if isinstance(in_content, dict) and in_content.get('isActive'):
            return "Подготовка контента"

        # 🔧 Ремонт
        in_repair = statuses.get('inRepair')
        if in_repair is True:
            return "🔧 Ремонт"
        if isinstance(in_repair, dict) and in_repair.get('isActive'):
            return "🔧 Ремонт"

        # ⚙️ Предпродажная Подготовка
        in_preparation = statuses.get('inPresalePreparation')
        if in_preparation is True:
            return "⚙️ Подготовка"
        if isinstance(in_preparation, dict) and in_preparation.get('isActive'):
            return "⚙️ Подготовка"

        # 🔒 Резерв
        in_reserve = statuses.get('inReserve')
        if in_reserve is True:
            return "🔒 Резерв"
        if isinstance(in_reserve, dict) and in_reserve.get('isActive'):
            return "🔒 Резерв"

        # Логистика
        in_logistics = statuses.get('inLogistics')
        if in_logistics is True:
            return "Логистика"
        if isinstance(in_logistics, dict) and in_logistics.get('isActive'):
            return "Логистика"

        # Юристы
        in_legal = statuses.get('inLegal')
        if in_legal is True:
            return "Юридические проблемы"
        if isinstance(in_legal, dict) and in_legal.get('isActive'):
            return "Юридические проблемы"

        # Прочие проблемы
        in_problems = statuses.get('inProblems')
        if in_problems is True:
            return "Прочие проблемы"
        if isinstance(in_problems, dict) and in_problems.get('isActive'):
            return "Прочие проблемы"

        # ✅ В продаже
        if vehicle.get('isInSale') is True:
            return "✅ Авто в продаже"

        # ❓ Неизвестный статус
        active_statuses = [k for k, v in statuses.items() if v]
        if active_statuses:
            return f"❓ Другое ({', '.join(active_statuses)})"

        return "❓ Статус не определён"

    async def close(self):
        """Закрытие сессии"""
        if self._session and not self._session.closed:
            await self._session.close()
            logger.info("🔌 Сессия закрыта")