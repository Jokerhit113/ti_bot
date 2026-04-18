# database/repositories/work_repo.py
import logging
from typing import Optional, List, Dict
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, distinct, and_
from database.models import WorkCost, MonthlyWork, MonthlyPhotographer, EngineCheckLog

logger = logging.getLogger(__name__)


class WorkRepository:
    """Репозиторий для учёта выполненных работ"""

    def __init__(self, session: AsyncSession):
        self.session = session

    # ==================== СТОИМОСТЬ РАБОТ ====================

    async def get_work_cost(self, service_code: str) -> Optional[WorkCost]:
        """Получить стоимость работы по коду"""
        stmt = select(WorkCost).where(WorkCost.service_code == service_code)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all_work_costs(self) -> List[WorkCost]:
        """Получить все стоимости работ"""
        stmt = select(WorkCost).where(WorkCost.is_active == True).order_by(WorkCost.service_name)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def update_work_cost(self, service_code: str, price: int) -> bool:
        """Обновить стоимость работы"""
        stmt = select(WorkCost).where(WorkCost.service_code == service_code)
        result = await self.session.execute(stmt)
        work = result.scalar_one_or_none()

        if not work:
            return False

        work.price = price
        await self.session.commit()
        return True

    async def init_work_costs(self, services: Dict[str, List[tuple]]):
        """Инициализировать таблицу стоимостей работ"""
        for category, works in services.items():
            for name, code in works:
                existing = await self.get_work_cost(code)
                if not existing:
                    work = WorkCost(
                        service_code=code,
                        service_name=name.replace("🚗 ", "").replace("🌟", "").strip(),
                        price=0
                    )
                    self.session.add(work)

        await self.session.commit()
        logger.info("💰 Таблица стоимостей работ инициализирована")

    # ==================== РАБОТЫ ПОДГОТОВЩИКОВ ====================

    async def add_work(
            self,
            preparer_id: int,
            preparer_name: str,
            vin: str,
            vehicle_id: Optional[int],
            service_code: str,
            service_name: str,
            price: int,
            year: int,
            month: int
    ) -> MonthlyWork:
        """Добавить выполненную работу"""
        stmt = select(MonthlyWork).where(
            and_(
                MonthlyWork.preparer_id == preparer_id,
                MonthlyWork.vin == vin,
                MonthlyWork.service_code == service_code,
                MonthlyWork.year == year,
                MonthlyWork.month == month
            )
        )
        result = await self.session.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            return existing

        work = MonthlyWork(
            year=year,
            month=month,
            preparer_id=preparer_id,
            preparer_name=preparer_name,
            vin=vin,
            vehicle_id=vehicle_id,
            service_code=service_code,
            service_name=service_name,
            price=price
        )
        self.session.add(work)
        return work

    async def get_all_preparers_summary(self, year: int, month: int) -> List[Dict]:
        """Получить сводку по всем подготовщикам за месяц"""
        stmt = select(
            MonthlyWork.preparer_id,
            MonthlyWork.preparer_name,
            func.count(MonthlyWork.id).label('total_works'),
            func.sum(MonthlyWork.price).label('total_price'),
            func.count(distinct(MonthlyWork.vin)).label('total_vehicles')
        ).where(
            and_(
                MonthlyWork.year == year,
                MonthlyWork.month == month
            )
        ).group_by(MonthlyWork.preparer_id, MonthlyWork.preparer_name)

        result = await self.session.execute(stmt)

        return [
            {
                'preparer_id': row.preparer_id,
                'preparer_name': row.preparer_name,
                'total_works': row.total_works,
                'total_price': row.total_price or 0,
                'total_vehicles': row.total_vehicles
            }
            for row in result.all()
        ]

    # 🔧 НОВЫЕ МЕТОДЫ ДЛЯ ДЕТАЛЬНЫХ ОТЧЁТОВ

    # database/repositories/work_repo.py (добавь в конец класса WorkRepository)

    async def get_engine_checks_count(self, checker_id: int, year: int, month: int) -> int:
        """
        Получить количество сверок двигателя подготовщиком за месяц
        """
        from sqlalchemy import extract

        stmt = select(func.count(EngineCheckLog.id)).where(
            and_(
                EngineCheckLog.checker_id == checker_id,
                extract('year', EngineCheckLog.checked_at) == year,
                extract('month', EngineCheckLog.checked_at) == month
            )
        )

        result = await self.session.execute(stmt)
        count = result.scalar()
        return count or 0

    async def get_all_preparers_detailed_summary(self, year: int, month: int) -> List[Dict]:
        """
        Получить список всех подготовщиков за месяц
        для выбора детального отчёта (с учётом сверок двигателя)
        """
        from sqlalchemy import extract

        # Получаем все работы подготовщиков
        stmt = select(
            MonthlyWork.preparer_id,
            MonthlyWork.preparer_name,
            func.count(MonthlyWork.id).label('total_works'),
            func.sum(MonthlyWork.price).label('total_price'),
            func.count(distinct(MonthlyWork.vin)).label('total_vehicles')
        ).where(
            and_(
                MonthlyWork.year == year,
                MonthlyWork.month == month
            )
        ).group_by(MonthlyWork.preparer_id, MonthlyWork.preparer_name)

        result = await self.session.execute(stmt)

        preparers = [
            {
                'preparer_id': row.preparer_id,
                'preparer_name': row.preparer_name,
                'total_works': row.total_works,
                'total_price': row.total_price or 0,
                'total_vehicles': row.total_vehicles,
                'engine_checks': 0  # Пока 0, заполним ниже
            }
            for row in result.all()
        ]

        # 🔧 Добавляем количество сверок двигателя для каждого подготовщика
        for prep in preparers:
            engine_checks = await self.get_engine_checks_count(
                prep['preparer_id'],
                year,
                month
            )
            prep['engine_checks'] = engine_checks

        return preparers

    async def get_preparer_detailed_report(self, preparer_id: int, year: int, month: int) -> List[Dict]:
        """
        Получить детальный отчёт по работам подготовщика
        с группировкой по VIN и датам
        """
        stmt = select(MonthlyWork).where(
            and_(
                MonthlyWork.preparer_id == preparer_id,
                MonthlyWork.year == year,
                MonthlyWork.month == month
            )
        ).order_by(MonthlyWork.completed_at.desc())

        result = await self.session.execute(stmt)
        works = result.scalars().all()

        # Группируем по VIN
        grouped = {}
        for work in works:
            vin = work.vin

            if vin not in grouped:
                grouped[vin] = {
                    'vin': vin,
                    'vehicle_id': work.vehicle_id,
                    'works': [],
                    'total_price': 0,
                    'dates': set()
                }

            grouped[vin]['works'].append({
                'service_name': work.service_name,
                'price': work.price,
                'completed_at': work.completed_at
            })
            grouped[vin]['total_price'] += work.price
            grouped[vin]['dates'].add(work.completed_at.strftime('%d.%m.%Y'))

        # Конвертируем в список
        report = []
        for vin, data in grouped.items():
            report.append({
                'vin': vin,
                'vehicle_id': data['vehicle_id'],
                'works': data['works'],
                'total_price': data['total_price'],
                'dates': sorted(list(data['dates']), reverse=True)
            })

        return report

    # ==================== РАБОТЫ ФОТОГРАФОВ ====================

    async def add_photo_work(
            self,
            photographer_id: int,
            photographer_name: str,
            vin: str,
            vehicle_id: Optional[int],
            year: int,
            month: int
    ) -> MonthlyPhotographer:
        """Добавить работу фотографа"""
        stmt = select(MonthlyPhotographer).where(
            and_(
                MonthlyPhotographer.photographer_id == photographer_id,
                MonthlyPhotographer.vin == vin,
                MonthlyPhotographer.year == year,
                MonthlyPhotographer.month == month
            )
        )
        result = await self.session.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            return existing

        photo = MonthlyPhotographer(
            year=year,
            month=month,
            photographer_id=photographer_id,
            photographer_name=photographer_name,
            vin=vin,
            vehicle_id=vehicle_id
        )
        self.session.add(photo)
        return photo

    async def get_all_photographers_summary(self, year: int, month: int) -> List[Dict]:
        """Получить сводку по всем фотографам за месяц"""
        stmt = select(
            MonthlyPhotographer.photographer_id,
            MonthlyPhotographer.photographer_name,
            func.count(MonthlyPhotographer.id).label('total_photos'),
            func.count(distinct(MonthlyPhotographer.vin)).label('total_vehicles')
        ).where(
            and_(
                MonthlyPhotographer.year == year,
                MonthlyPhotographer.month == month
            )
        ).group_by(MonthlyPhotographer.photographer_id, MonthlyPhotographer.photographer_name)

        result = await self.session.execute(stmt)

        return [
            {
                'photographer_id': row.photographer_id,
                'photographer_name': row.photographer_name,
                'total_photos': row.total_photos,
                'total_vehicles': row.total_vehicles
            }
            for row in result.all()
        ]

    # ==================== СВЕРКА ДВИГАТЕЛЯ ====================

    async def add_engine_check(
            self,
            vin: Optional[str] = None,
            vehicle_id: Optional[int] = None,
            checker_id: int = None,
            checker_name: str = None,
            result: str = None
    ) -> EngineCheckLog:
        """Добавить запись о сверке двигателя (VIN опционально)"""
        log = EngineCheckLog(
            vin=vin,
            vehicle_id=vehicle_id,
            checker_id=checker_id,
            checker_name=checker_name,
            result=result
        )
        self.session.add(log)
        logger.info(f"🔢 Сверка двигателя: {vin or 'Без VIN'} - {result}")
        return log

    async def get_engine_checks(self, checker_id: int, year: int, month: int) -> List[EngineCheckLog]:
        """Получить все сверки двигателя за месяц"""
        from sqlalchemy import extract

        stmt = select(EngineCheckLog).where(
            and_(
                EngineCheckLog.checker_id == checker_id,
                extract('year', EngineCheckLog.checked_at) == year,
                extract('month', EngineCheckLog.checked_at) == month
            )
        ).order_by(EngineCheckLog.checked_at.desc())

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_engine_checks_summary(self, year: int, month: int) -> List[Dict]:
        """Получить сводку по сверкам двигателя за месяц"""
        from sqlalchemy import extract

        stmt = select(
            EngineCheckLog.checker_id,
            EngineCheckLog.checker_name,
            func.count(EngineCheckLog.id).label('total_checks'),
            func.sum(EngineCheckLog.result == 'match').label('match_count'),
            func.sum(EngineCheckLog.result == 'not_match').label('not_match_count'),
            func.sum(EngineCheckLog.result == 'unreadable').label('unreadable_count')
        ).where(
            and_(
                extract('year', EngineCheckLog.checked_at) == year,
                extract('month', EngineCheckLog.checked_at) == month
            )
        ).group_by(EngineCheckLog.checker_id, EngineCheckLog.checker_name)

        result = await self.session.execute(stmt)

        return [
            {
                'checker_id': row.checker_id,
                'checker_name': row.checker_name,
                'total_checks': row.total_checks,
                'match_count': row.match_count or 0,
                'not_match_count': row.not_match_count or 0,
                'unreadable_count': row.unreadable_count or 0
            }
            for row in result.all()
        ]

    # database/repositories/work_repo.py (добавь в конец класса WorkRepository)

    async def get_engine_checks_count(self, checker_id: int, year: int, month: int) -> int:
        """
        Получить количество сверок двигателя подготовщиком за месяц
        """
        from sqlalchemy import extract

        stmt = select(func.count(EngineCheckLog.id)).where(
            and_(
                EngineCheckLog.checker_id == checker_id,
                extract('year', EngineCheckLog.checked_at) == year,
                extract('month', EngineCheckLog.checked_at) == month
            )
        )

        result = await self.session.execute(stmt)
        count = result.scalar()
        return count or 0