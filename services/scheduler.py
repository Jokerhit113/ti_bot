# services/scheduler.py
import asyncio
import logging
from datetime import datetime
from typing import List
from aiogram import Bot

from services.get_datetime import YEKATERINBURG_TZ
from services.report_service import ReportService
import pytz

logger = logging.getLogger(__name__)


class SchedulerService:
    """Сервис планирования задач"""

    def __init__(self, bot: Bot):
        self.bot = bot
        self.report_service = ReportService(bot)
        self._task = None
        self._is_running = False

        # 🕐 Время отчётов (часы по Екатеринбургу)
        self.report_times = [8, 12, 15, 18]

        # 👥 Должности получателей отчётов
        self.report_positions = [
            "Главный Администратор",
            "Руководитель",
            "Менеджер по приёму",
            "Главный техник",
            "Фотограф"
        ]

    async def _wait_until_next_report(self) -> float:
        """
        Вычислить время до следующего отчёта

        :return: количество секунд до следующего отчёта
        """
        now = datetime.now(YEKATERINBURG_TZ)

        # Находим следующее время отчёта
        next_report = None
        for hour in self.report_times:
            report_time = now.replace(hour=hour, minute=0, second=0, microsecond=0)
            if report_time > now:
                next_report = report_time
                break

        # Если сегодня отчёты уже прошли — завтра в 8:00
        if next_report is None:
            tomorrow = now.replace(day=now.day + 1, hour=8, minute=0, second=0, microsecond=0)
            next_report = tomorrow

        # Вычисляем разницу в секундах
        delay = (next_report - now).total_seconds()

        logger.info(f"⏰ Следующий отчёт в {next_report.strftime('%H:%M')} (через {delay / 3600:.1f} ч)")

        return delay

    async def _send_reports_loop(self):
        """Цикл отправки отчётов"""
        while self._is_running:
            try:
                # Ждём до следующего времени отчёта
                delay = await self._wait_until_next_report()

                if delay > 0:
                    await asyncio.sleep(delay)

                # Отправляем отчёт
                if self._is_running:
                    logger.info("🕐 Время отправлять отчёт по складу")
                    await self.report_service.send_stock_report(self.report_positions)

            except asyncio.CancelledError:
                logger.info("🛑 Цикл отчётов остановлен")
                break
            except Exception as e:
                logger.error(f"❌ Ошибка в цикле отчётов: {e}")
                await asyncio.sleep(60)  # Пауза перед следующей попыткой

    def start(self):
        """Запустить планировщик"""
        if not self._is_running:
            self._is_running = True
            self._task = asyncio.create_task(self._send_reports_loop())
            logger.info("✅ Планировщик отчётов запущен")

    async def stop(self):
        """Остановить планировщик"""
        if self._is_running:
            self._is_running = False
            if self._task:
                self._task.cancel()
                try:
                    await self._task
                except asyncio.CancelledError:
                    pass
            logger.info("🛑 Планировщик отчётов остановлен")

    async def send_report_now(self, positions: List[str] = None):
        """
        Отправить отчёт немедленно (для тестирования)

        :param positions: список должностей (по умолчанию из настроек)
        """
        if positions is None:
            positions = self.report_positions

        logger.info("📩 Отправка отчёта по запросу")
        # 🔧 ИСПРАВЛЕНО: Возвращаем sent_count
        sent_count = await self.report_service.send_stock_report(positions)
        return sent_count  # ← Добавь return