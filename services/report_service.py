# services/report_service.py
import logging
from datetime import datetime
from typing import List
from sqlalchemy import select
from database.session import async_session
from database.models import AdminUser
from database.repositories.vehicle_repo import VehicleRepository
from setting import YEKATERINBURG_TZ
import pytz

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
            # 🔧 Добавляем логирование для отладки
            logger.info(f"🔍 Ищем пользователей с должностями: {positions}")
            logger.info(f"🔍 Тип positions: {type(positions)}")

            # 🔧 Проверяем что список не пустой
            if not positions:
                logger.error("❌ positions пустой!")
                return []

            # 🔧 Добавляем фильтр is_active == True
            stmt = select(AdminUser).where(
                AdminUser.position.in_(positions),
                AdminUser.is_active == True  # ← Только активные пользователи
            )

            result = await session.execute(stmt)
            users = result.scalars().all()

            # 🔧 Логируем результаты
            logger.info(f"✅ Найдено пользователей: {len(users)}")
            for user in users:
                logger.info(
                    f"   👤 {user.first_name} {user.last_name} - '{user.position}' (ID: {user.user_id}, active: {user.is_active})")

            user_ids = [user.user_id for user in users]
            return user_ids

    async def generate_stock_report(self) -> str:
        """
        Сгенерировать текстовый отчёт по складу

        :return: строка с отчётом
        """
        async with async_session() as session:
            repo = VehicleRepository(session)
            stats = await repo.get_sync_stats()
            await session.close()

        # Текущее время Екатеринбурга
        now = datetime.now(YEKATERINBURG_TZ)
        date_str = now.strftime('%d.%m.%Y %H:%M')

        # 🔧 Получаем данные из stats (правильные ключи из get_sync_stats)
        total = stats.get('total_vehicles', 0)
        sale = stats.get('in_sale', 0)
        not_sale = total - sale

        # Статусы из MaxPoster API (camelCase)
        in_content = stats.get('inContent', 0)  # 📸 Подготовка контента
        in_repair = stats.get('inRepair', 0)  # 🔧 Ремонт
        in_presale = stats.get('inPresalePreparation', 0)  # ⚙️ Подготовка
        in_reserve = stats.get('inReserve', 0)  # 🔒 Резерв
        in_logistics = stats.get('inLogistics', 0)  # 🛤 Логистика
        in_legal = stats.get('inLegal', 0)  # 🚨 Юридические проблемы
        in_problems = stats.get('inProblems', 0)  # 🧾 Прочие проблемы

        # Автомобили в ожидании (не в продаже и не в известных статусах)
        known_statuses = in_content + in_repair + in_presale + in_reserve + in_logistics + in_legal + in_problems
        cars_await = max(0, not_sale - known_statuses)

        # 🔧 Формируем текст отчёта
        report = (
            f"📊 <b>Отчёт по складу на {date_str}</b>\n\n"
            f"🚗 <b>Всего автомобилей на складе:</b> {total}\n\n"
            f"✅ <b>В продаже:</b> {sale}\n"
            f"❌ <b>Не в продаже:</b> {not_sale}\n\n"
        )

        # 🔧 Добавляем статусы (только если > 0)
        if in_content > 0:
            report += f"📸 Подготовка контента: {in_content}\n"
        if in_repair > 0:
            report += f"🔧 Ремонт: {in_repair}\n"
        if in_presale > 0:
            report += f"⚙️ Подготовка: {in_presale}\n"
        if in_reserve > 0:
            report += f"🔒 Резерв: {in_reserve}\n"
        if in_logistics > 0:
            report += f"🛤 Логистика: {in_logistics}\n"
        if in_legal > 0:
            report += f"🚨 Юридические проблемы: {in_legal}\n"
        if in_problems > 0:
            report += f"🧾 Прочие проблемы: {in_problems}\n"
        if cars_await > 0:
            report += f"⏳ В ожидании: {cars_await}\n"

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