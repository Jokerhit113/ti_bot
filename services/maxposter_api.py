# services/maxposter_api.py (Исправленный фрагмент)
import aiohttp
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
from services.get_datetime import get_datetime_naive

# ✅ Исправлено: __name__ вместо name
logger = logging.getLogger(__name__)

@dataclass
class VehicleInfo:
    brand: str = "Не указано"
    model: str = "Не указано"
    modification: str = "Не указано"
    complectation: str = "Не указана"
    year: int = 0
    mileage: int = 0
    vin: str = "Не указано"
    source: str = "Не указан"
    notice: str = "Заметки не прописаны"
    status: str = "Не определён"
    status_note: str = "Заметки не прописаны"
    contract_type: str = "Не указан"
    acquisition_date: Optional[str] = None
    days_on_stock: int = 0
    price: Optional[int] = None
    is_in_sale: bool = False
    autoteka: str = "Ещё не скачена"
    photos: List[str] = field(default_factory=list)
    first_photo: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    vehicle_id: Optional[int] = None
    raw_data: Optional[Dict[str, Any]] = None

class MaxPosterAPI:
    # ✅ Исправлено: убраны пробелы в URL
    BASE_URL = "https://api.maxposter.ru/partners-api"
    MAX_LIMIT = 100

    def __init__(self, auth_token: str):
        if not auth_token:
            raise ValueError("auth_token не может быть пустым")
        # ✅ Исправлено: убраны пробелы в f-string
        self.auth_header = f"Basic {auth_token.strip()}"
        self._session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                headers={
                    "Authorization": self.auth_header,
                    "Content-Type": "application/json"
                },
                timeout=aiohttp.ClientTimeout(total=45)
            )
        return self._session

    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()
            logger.info("🔌 Сессия закрыта")

    # services/maxposter_api.py (добавь в класс MaxPosterAPI)

    async def remove_vehicle_status(
            self,
            vehicle_id: int,
            status_type: str = "content_preparation",
            deletion_comment: str = "Фотосессия завершена"
    ) -> bool:
        """
        Снятие статуса с автомобиля через MaxPoster API

        :param vehicle_id: ID автомобиля из MaxPoster
        :param status_type: тип статуса (по умолчанию "content_preparation")
        :param deletion_comment: комментарий для удаления статуса
        :return: True если успешно, False если ошибка
        """
        # 🔧 Используем правильный атрибут сессии и метод получения
        session = await self._get_session()

        # Формируем URL (проверь что BASE_URL не дублирует путь)
        # Если self.BASE_URL = "https://api.maxposter.ru/partners-api"
        url = f"{self.BASE_URL}/vehicles/{vehicle_id}/{status_type}/delete"

        # Тело запроса
        payload = {
            "deletionComment": deletion_comment
        }

        headers = {
            "Authorization": self.auth_header,
            "Content-Type": "application/json"
        }

        try:
            async with session.post(url, json=payload, headers=headers) as resp:
                logger.info(f"🗑️ Запрос снятия статуса: {resp.url} | Статус: {resp.status}")

                if resp.status in (200, 204):
                    logger.info(f"✅ Статус '{status_type}' успешно снят с авто {vehicle_id}")
                    return True
                elif resp.status == 404:
                    logger.warning(f"⚠️ Автомобиль {vehicle_id} или статус '{status_type}' не найден")
                elif resp.status == 401:
                    logger.error(f"❌ Ошибка авторизации: проверь MAXPOSTER_TOKEN")
                elif resp.status == 403:
                    logger.error(f"❌ Доступ запрещён: токен не имеет прав на изменение статусов")
                else:
                    error_text = await resp.text()
                    logger.error(f"❌ Ошибка API {resp.status}: {error_text[:200]}")

        except aiohttp.ClientConnectorError as e:
            logger.error(f"❌ Не удалось подключиться к API: {e}")
        except Exception as e:
            logger.error(f"❌ Исключение при снятии статуса: {type(e).__name__}: {e}", exc_info=True)

        return False

    # services/maxposter_api.py — метод _fetch_vehicles_page
    async def _fetch_vehicles_page(
            self,
            limit: int,
            offset: int,
            status: str,
            date_from: datetime,
            date_to: datetime
    ) -> List[Dict[str, Any]]:
        """Получает одну страницу данных от API"""

        # 🔧 Пересоздаём сессию если она закрыта
        session = await self._get_session()
        if session.closed:
            self._session = None
            session = await self._get_session()

        url = f"{self.BASE_URL}/vehicles/{status}"  # ✅ Убедись: нет пробелов в URL!

        payload = {
            "limit": limit,
            "offset": offset,
            "filters": [{
                "fields": "acquisitionDate",
                "type": "between",
                "value": [date_from.isoformat(), date_to.isoformat()]
            }],
            "orders": ["-acquisitionDate"]
        }

        try:
            async with session.post(url, json=payload) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"❌ API Error {response.status}: {error_text[:300]}")
                    return []
                data = await response.json()
                return data.get('data', {}).get('vehicles', [])

        except aiohttp.ServerDisconnectedError:
            logger.warning("⚠️ Сервер разорвал соединение, пробуем ещё раз...")
            # Пересоздаём сессию и пробуем ещё раз
            self._session = None
            session = await self._get_session()
            async with session.post(url, json=payload) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('data', {}).get('vehicles', [])
            return []

    async def get_vehicles_from_stock(
        self,
        status: str = "active",
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        max_vehicles: Optional[int] = None,
        return_raw: bool = False
    ) -> List[VehicleInfo]:
        if date_from is None:
            date_from = get_datetime_naive() - timedelta(days=1000)
        if date_to is None:
            date_to = get_datetime_naive()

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

        result = []
        for v in all_vehicles_raw:
            vehicle_info = self._parse_vehicle_data(v, return_raw=return_raw)
            result.append(vehicle_info)

        return result

    def _parse_vehicle_data(self, vehicle: Dict[str, Any], return_raw: bool = False) -> VehicleInfo:
        brand = vehicle.get('brand', {}).get('name', 'Не указано')
        model = vehicle.get('model', {}).get('name', 'Не указано')
        modification = vehicle.get('modification', {}).get('name', 'Не указано')
        complectation = (vehicle.get('complectation') or {}).get('name', "Не указана") or 'Не указана'
        year = vehicle.get('year', 0)
        mileage = vehicle.get('mileage', 0)
        vin = vehicle.get('vin', 'Не указано')
        if vin is None:
            vin = vehicle.get('bodyNumber', 'Не указано')
        source = vehicle.get('leadSource', {}).get('name', 'Не указан')
        notice = vehicle.get('noticePlain', '') or vehicle.get('notice', '') or 'Не прописаны'
        status = self._parse_vehicle_status(vehicle)
        status_note = self._parse_status_note(status, vehicle)
        contract_type = vehicle.get('acquisitionSource', 'Не указан')
        acquisition_date = vehicle.get('acquisitionDate', 'Не указана')
        days_on_stock = vehicle.get('daysInStock', 0)
        price = vehicle.get('price')
        is_in_sale = vehicle.get('isInSale', False)
        autoteka = (vehicle.get('autotekaReportLinks') or {}).get('web', "Ещё не скачена") or 'Ещё не скачена'

        # Обработка тегов
        tags_raw = vehicle.get('tags', []) or []
        tags = []
        for tag in tags_raw:
            if isinstance(tag, dict):
                tag_name = tag.get('name')
                if tag_name:
                    tags.append(str(tag_name))
            else:
                tags.append(str(tag))

        # Обработка фото
        photos = vehicle.get('photos', []) or []
        if not photos:
            photos = vehicle.get('images', []) or []

        first_photo = None
        if photos:
            if isinstance(photos[0], dict):
                first_photo = photos[0].get('url') or photos[0].get('imageUrl')
            else:
                first_photo = photos[0]

        vehicle_id = vehicle.get('id')

        return VehicleInfo(
            brand=brand,
            model=model,
            modification=modification,
            complectation=complectation,
            year=year,
            mileage=mileage,
            vin=vin,
            source=source,
            notice=notice,
            status=status,
            status_note=status_note,
            contract_type=contract_type,
            acquisition_date=acquisition_date,
            days_on_stock=days_on_stock,
            price=price,
            is_in_sale=is_in_sale,
            autoteka=autoteka,
            tags=tags,
            photos=photos,
            first_photo=first_photo,
            vehicle_id=vehicle_id,
            raw_data=vehicle if return_raw else None
        )

    def _parse_status_note(self, status, vehicle: Dict[str, Any]):
        if status == "📸 Подготовка контента":
            status_note = vehicle.get('statuses', {}).get('inContent', {}).get('creationComment', 'Нет заметок') or 'Задачи не прописаны'
        elif status == "🔧 Ремонт":
            status_note = vehicle.get('statuses', {}).get('inRepair', {}).get('creationComment', 'Нет заметок') or 'Задачи не прописаны'
        elif status == "⚙️ Подготовка":
            status_note = vehicle.get('statuses', {}).get('inPresalePreparation', {}).get('creationComment', 'Нет заметок') or 'Задачи не прописаны'
        elif status == "🔒 Резерв":
            status_note = vehicle.get('statuses', {}).get('inReserve', {}).get('creationComment', 'Нет заметок') or 'Задачи не прописаны'
        elif status == "🛤 Логистика":
            status_note = vehicle.get('statuses', {}).get('inLogistics', {}).get('creationComment', 'Нет заметок') or 'Задачи не прописаны'
        elif status == "🚨 Юридические проблемы":
            status_note = vehicle.get('statuses', {}).get('inLegal', {}).get('creationComment', 'Нет заметок') or 'Задачи не прописаны'
        elif status == "🧾 Прочие проблемы":
            status_note = vehicle.get('statuses', {}).get('inProblems', {}).get('creationComment', 'Нет заметок') or 'Задачи не прописаны'
        else:
            status_note = f"Задачи не прописаны! {status}"

        return status_note

    def _parse_vehicle_status(self, vehicle: Dict[str, Any]) -> str:
        statuses = vehicle.get('statuses') or {}

        in_content = statuses.get('inContent')
        if in_content is True:
            return "📸 Подготовка контента"
        if isinstance(in_content, dict) and in_content.get('isActive'):
            return "📸 Подготовка контента"

        in_repair = statuses.get('inRepair')
        if in_repair is True:
            return "🔧 Ремонт"
        if isinstance(in_repair, dict) and in_repair.get('isActive'):
            return "🔧 Ремонт"

        in_preparation = statuses.get('inPresalePreparation')
        if in_preparation is True:
            return "⚙️ Подготовка"
        if isinstance(in_preparation, dict) and in_preparation.get('isActive'):
            return "⚙️ Подготовка"

        in_reserve = statuses.get('inReserve')
        if in_reserve is True:
            return "🔒 Резерв"
        if isinstance(in_reserve, dict) and in_reserve.get('isActive'):
            return "🔒 Резерв"

        in_logistics = statuses.get('inLogistics')
        if in_logistics is True:
            return "🛤 Логистика"
        if isinstance(in_logistics, dict) and in_logistics.get('isActive'):
            return "🛤 Логистика"

        in_legal = statuses.get('inLegal')
        if in_legal is True:
            return "🚨 Юридические проблемы"
        if isinstance(in_legal, dict) and in_legal.get('isActive'):
            return "🚨 Юридические проблемы"

        in_problems = statuses.get('inProblems')
        if in_problems is True:
            return "🧾 Прочие проблемы"
        if isinstance(in_problems, dict) and in_problems.get('isActive'):
            return "🧾 Прочие проблемы"

        if vehicle.get('isInSale') is True:
            return "✅ Авто в продаже"

        active_statuses = [k for k, v in statuses.items() if v]

        if active_statuses:
            return f"⚠️ Авто не в продаже"

        return "❓ Статус не определён"

