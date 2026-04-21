# database/repositories/vehicle_repo.py
import json
import logging
from typing import Optional, List, Set
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, func
from database.models import Vehicle
from services.maxposter_api import VehicleInfo
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class VehicleRepository:
    """Репозиторий для работы с автомобилями в БД"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def upsert_vehicle(self, vehicle_data: VehicleInfo) -> Vehicle:
        """
        Добавить или обновить автомобиль (UPSERT)

        :param vehicle_data: данные из API
        :return: объект Vehicle из БД
        """
        # Проверяем существование по VIN
        stmt = select(Vehicle).where(Vehicle.vin == vehicle_data.vin)
        result = await self.session.execute(stmt)
        existing = result.scalar_one_or_none()

        # Преобразуем списки в JSON-строки
        tags_json = json.dumps(vehicle_data.tags, ensure_ascii=False) if vehicle_data.tags else "[]"
        photos_json = json.dumps(vehicle_data.photos, ensure_ascii=False) if vehicle_data.photos else "[]"

        if existing:
            # 🔄 Обновляем существующую запись
            existing.brand = vehicle_data.brand
            existing.model = vehicle_data.model
            existing.modification = vehicle_data.modification
            existing.complectation = vehicle_data.complectation
            existing.year = vehicle_data.year
            existing.mileage = vehicle_data.mileage
            existing.source = vehicle_data.source
            existing.notice = vehicle_data.notice
            existing.status = vehicle_data.status
            existing.status_note = vehicle_data.status_note
            existing.contract_type = vehicle_data.contract_type
            existing.acquisition_date = vehicle_data.acquisition_date
            existing.days_on_stock = vehicle_data.days_on_stock
            existing.price = vehicle_data.price
            existing.is_in_sale = vehicle_data.is_in_sale
            existing.autoteka = vehicle_data.autoteka
            existing.tags = tags_json
            existing.photos = photos_json
            existing.first_photo = vehicle_data.first_photo
            existing.vehicle_id = vehicle_data.vehicle_id
            existing.synced_at = datetime.now(timezone.utc)

            logger.debug(f"🔄 Обновлён авто: {vehicle_data.vin}")
            return existing
        else:
            # ➕ Создаём новую запись
            new_vehicle = Vehicle(
                vin=vehicle_data.vin,
                brand=vehicle_data.brand,
                model=vehicle_data.model,
                modification=vehicle_data.modification,
                complectation=vehicle_data.complectation,
                year=vehicle_data.year,
                mileage=vehicle_data.mileage,
                source=vehicle_data.source,
                notice=vehicle_data.notice,
                status=vehicle_data.status,
                status_note=vehicle_data.status_note,
                contract_type=vehicle_data.contract_type,
                acquisition_date=vehicle_data.acquisition_date,
                days_on_stock=vehicle_data.days_on_stock,
                price=vehicle_data.price,
                is_in_sale=vehicle_data.is_in_sale,
                autoteka=vehicle_data.autoteka,
                tags=tags_json,
                photos=photos_json,
                first_photo=vehicle_data.first_photo,
                vehicle_id=vehicle_data.vehicle_id,
                synced_at=datetime.now(timezone.utc)
            )
            self.session.add(new_vehicle)
            logger.debug(f"➕ Добавлен авто: {vehicle_data.vin}")
            return new_vehicle

    async def delete_vehicle_by_vin(self, vin: str) -> bool:
        """Удалить автомобиль по VIN"""
        stmt = delete(Vehicle).where(Vehicle.vin == vin)
        result = await self.session.execute(stmt)
        return result.rowcount > 0

    async def delete_vehicles_not_in_list(self, current_vins: Set[str]) -> int:
        """
        Удалить все автомобили, которых нет в текущем списке VIN

        :param current_vins: множество VIN-кодов из текущей синхронизации
        :return: количество удалённых записей
        """
        if not current_vins:
            # Если список пуст — удаляем всё (крайний случай)
            stmt = delete(Vehicle)
        else:
            # Удаляем те, чьих VIN нет в current_vins
            stmt = delete(Vehicle).where(Vehicle.vin.not_in(current_vins))

        result = await self.session.execute(stmt)
        deleted_count = result.rowcount

        if deleted_count > 0:
            logger.info(f"🗑️ Удалено {deleted_count} автомобилей, отсутствующих в API")

        return deleted_count

    async def sync_vehicles(self, vehicles: List[VehicleInfo]) -> dict:
        """
        Полная синхронизация: UPSERT новых/обновлённых + DELETE отсутствующих

        :param vehicles: список автомобилей из API
        :return: статистика синхронизации
        """
        stats = {
            'added': 0,
            'updated': 0,
            'deleted': 0,
            'total': len(vehicles)
        }

        # Собираем все VIN из текущей синхронизации
        current_vins: Set[str] = set()

        # Шаг 1: UPSERT всех автомобилей из API
        for vehicle_data in vehicles:
            current_vins.add(vehicle_data.vin)

            try:
                db_vehicle = await self.upsert_vehicle(vehicle_data)

                # Проверяем, новое или обновлённое
                if db_vehicle.created_at == db_vehicle.updated_at:
                    stats['added'] += 1
                else:
                    stats['updated'] += 1

            except Exception as e:
                logger.error(f"❌ Ошибка при сохранении авто {vehicle_data.vin}: {e}")

        # Шаг 2: Удаляем автомобили, которых нет в API
        stats['deleted'] = await self.delete_vehicles_not_in_list(current_vins)

        logger.info(
            f"✅ Синхронизация завершена: "
            f"Добавлено: {stats['added']} | "
            f"Обновлено: {stats['updated']} | "
            f"Удалено: {stats['deleted']}"
        )

        return stats

    async def get_all_vehicles(self, status: Optional[str] = None) -> List[Vehicle]:
        """Получить все автомобили с опциональной фильтрацией по статусу"""
        stmt = select(Vehicle)
        if status:
            stmt = stmt.where(Vehicle.status == status)
        stmt = stmt.order_by(Vehicle.created_at.desc())
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_vehicle_by_vin(self, vin: str) -> Optional[Vehicle]:
        """Получить автомобиль по VIN"""
        stmt = select(Vehicle).where(Vehicle.vin == vin)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_vehicles_in_sale(self) -> List[Vehicle]:
        """Получить только автомобили в продаже"""
        stmt = select(Vehicle).where(Vehicle.is_in_sale == True)
        stmt = stmt.order_by(Vehicle.created_at.desc())
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_sync_stats(self) -> dict:
        """Получить статистику синхронизации"""
        stmt = select(
            func.count(Vehicle.id).label('total'),
            func.count(Vehicle.id).filter(Vehicle.is_in_sale == True).label('in_sale'),
            func.count(Vehicle.id).filter(Vehicle.status == "📸 Подготовка контента").label('inContent'),
            func.count(Vehicle.id).filter(Vehicle.status == "🔧 Ремонт").label('inRepair'),
            func.count(Vehicle.id).filter(Vehicle.status == "⚙️ Подготовка").label('inPresalePreparation'),
            func.count(Vehicle.id).filter(Vehicle.status == "🔒 Резерв").label('inReserve'),
            func.count(Vehicle.id).filter(Vehicle.status == "🛤 Логистика").label('inLogistics'),
            func.count(Vehicle.id).filter(Vehicle.status == "🚨 Юридические проблемы").label('inLegal'),
            func.count(Vehicle.id).filter(Vehicle.status == "🧾 Прочие проблемы").label('inProblems'),

            func.max(Vehicle.synced_at).label('last_sync')
        )
        result = await self.session.execute(stmt)
        row = result.one()

        return {
            'total_vehicles': row.total or 0,
            'in_sale': row.in_sale or 0,
            'inContent': row.inContent or 0,
            'inRepair': row.inRepair or 0,
            'inPresalePreparation': row.inPresalePreparation or 0,
            'inReserve': row.inReserve or 0,
            'inLogistics': row.inLogistics or 0,
            'inLegal': row.inLegal or 0,
            'inProblems': row.inProblems or 0,
            'last_sync': row.last_sync
        }
