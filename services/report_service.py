# services/report_service.py
import logging
from datetime import datetime
from typing import List
from sqlalchemy import select
from database.session import async_session
from database.models import AdminUser
from database.repositories.vehicle_repo import VehicleRepository

import pytz

from services.get_datetime import YEKATERINBURG_TZ

logger = logging.getLogger(__name__)


class ReportService:
    """Сервис для генерации и отправки отчётов"""

    def __init__(self, bot):
        self.bot = bot

    async def get_recipients(self, positions: List[str]) -> List[int]:
        """
        Получить список user_id пользователей с указанными должностями

        :param positions: список должностей
        :return: список user_id
        """
        async with async_session() as session:
            stmt = select(AdminUser).where(
                AdminUser.position.in_(positions),
                AdminUser.is_active == True
            )
            result = await session.execute(stmt)
            users = result.scalars().all()
            return [user.user_id for user in users]

    async def generate_stock_report(self) -> str:
        """
        Сгенерировать текстовый отчёт по складу

        :return: строка с отчётом
        """
        async with async_session() as session:
            repo = VehicleRepository(session)
            stats = await repo.get_stock_statistics()
            await session.close()

        # Текущее время Екатеринбурга
        now = datetime.now(YEKATERINBURG_TZ)
        date_str = now.strftime('%d.%m.%Y %H:%M')

        # Формируем текст отчёта
        report = (
            f"📊 <b>Отчёт по складу на {date_str}</b>\n\n"
            f"🚗 <b>Всего автомобилей на складе:</b> {stats['total']}\n\n"
            f"✅ <b>В продаже:</b> {stats['in_sale']}\n"
            f"❌ <b>Не в продаже:</b> {stats['not_in_sale']}\n\n"
        )

        # Добавляем статусы
        for status_name, count in stats['statuses'].items():
            if count > 0:  # Показываем только ненулевые статусы
                report += f"{status_name}: {count}\n"

        report += f"\n<i>Отчёт сформирован автоматически</i>"

        return report

    async def send_stock_report(self, positions: List[str]) -> int:
        """
        Отправить отчёт по складу пользователям с указанными должностями

        :param positions: список должностей для получения отчёта
        :return: количество отправленных сообщений
        """
        # Получаем список получателей
        recipients = await self.get_recipients(positions)

        if not recipients:
            logger.warning("⚠️ Нет получателей для отчёта")
            return 0

        # Генерируем отчёт
        report_text = await self.generate_stock_report()

        # Отправляем каждому получателю
        sent_count = 0
        for user_id in recipients:
            try:
                await self.bot.send_message(
                    chat_id=user_id,
                    text=report_text,
                    parse_mode="HTML"
                )
                sent_count += 1
                logger.info(f"📩 Отчёт отправлен пользователю {user_id}")
            except Exception as e:
                logger.error(f"❌ Не удалось отправить отчёт пользователю {user_id}: {e}")

        logger.info(f"✅ Отчёт отправлен {sent_count}/{len(recipients)} получателям")
        return sent_count