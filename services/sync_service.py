# services/sync_service.py
import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional
from database.session import async_session
from database.repositories.vehicle_repo import VehicleRepository
from services.maxposter_api import MaxPosterAPI, VehicleInfo
from setting import MAXPOSTER_TOKEN

logger = logging.getLogger(__name__)


class SyncService:
    """
    Сервис синхронизации данных с MaxPoster API
    Авто-обновление каждые 3 минуты
    """

    SYNC_INTERVAL = 180  # 3 минуты в секундах

    def __init__(self, api_token: str):
        self.api = MaxPosterAPI(auth_token=api_token)
        self.is_running = False
        self._task: Optional[asyncio.Task] = None
        self.last_sync: Optional[datetime] = None
        self.sync_count = 0

    # services/sync_service.py (фрагмент метода sync_once)
    async def sync_once(self) -> dict:
        """Выполнить одну синхронизацию"""
        logger.info("🔄 Начало синхронизации с MaxPoster API")
        start_time = datetime.now()

        stats = {
            'added': 0,
            'updated': 0,
            'total': 0,
            'errors': 0,
            'duration': 0
        }

        try:
            # Получаем данные из API
            vehicles = await self.api.get_vehicles_from_stock(
                status="active",
                max_vehicles=None
            )

            logger.info(f"📦 Получено {len(vehicles)} автомобилей из API")

            # ✅ Сохраняем в БД с правильным управлением сессией
            async with async_session() as session:
                repo = VehicleRepository(session)

                for vehicle in vehicles:
                    try:
                        db_vehicle = await repo.upsert_vehicle(vehicle)
                        if db_vehicle.created_at == db_vehicle.updated_at:
                            stats['added'] += 1
                        else:
                            stats['updated'] += 1
                    except Exception as e:
                        logger.error(f"❌ Ошибка сохранения авто {vehicle.vin}: {e}")
                        stats['errors'] += 1

                await session.commit()
                await session.close()  # ✅ Явно закрываем

            stats['total'] = len(vehicles)
            self.last_sync = datetime.now(timezone.utc)
            self.sync_count += 1

            duration = (datetime.now() - start_time).total_seconds()
            stats['duration'] = duration

            logger.info(
                f"✅ Синхронизация завершена за {duration:.2f}s | "
                f"Добавлено: {stats['added']} | "
                f"Обновлено: {stats['updated']} | "
                f"Ошибок: {stats['errors']}"
            )

        except Exception as e:
            logger.error(f"❌ Критическая ошибка синхронизации: {type(e).__name__}: {e}", exc_info=True)
            stats['errors'] += 1

        finally:
            await self.api.close()

        return stats
    async def _sync_loop(self):
        """Цикл автоматической синхронизации"""
        logger.info(f"🚀 Запуск цикла синхронизации (интервал: {self.SYNC_INTERVAL}s)")

        while self.is_running:
            try:
                await self.sync_once()
            except Exception as e:
                logger.error(f"❌ Ошибка в цикле синхронизации: {e}")

            # Ждём следующий интервал
            if self.is_running:
                logger.info(f"⏳ Следующая синхронизация через {self.SYNC_INTERVAL}s")
                await asyncio.sleep(self.SYNC_INTERVAL)

        logger.info("🛑 Цикл синхронизации остановлен")

    def start(self):
        """Запустить фоновую синхронизацию"""
        if self.is_running:
            logger.warning("⚠️ Синхронизация уже запущена")
            return

        self.is_running = True
        self._task = asyncio.create_task(self._sync_loop())
        logger.info("✅ Синхронизация запущена")

    async def stop(self):
        """Остановить фоновую синхронизацию"""
        if not self.is_running:
            return

        logger.info("🛑 Остановка синхронизации...")
        self.is_running = False

        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

        await self.api.close()
        logger.info("✅ Синхронизация остановлена")

    def get_status(self) -> dict:
        """Получить статус синхронизации"""
        return {
            'is_running': self.is_running,
            'last_sync': self.last_sync.isoformat() if self.last_sync else None,
            'sync_count': self.sync_count,
            'next_sync_in': self.SYNC_INTERVAL if self.is_running else None
        }