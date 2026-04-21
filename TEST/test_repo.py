# handlers/admin.py (добавь в конец файла)
from aiogram import Router, F
from aiogram.types import CallbackQuery
from handlers.admin_menu.admin import check_main_admin
from services.scheduler import SchedulerService
from setting import REPORT_POSITIONS

test_router_router = Router()

@test_router_router.callback_query(F.data == "send_stock_report_now")
async def handle_send_report_now(callback: CallbackQuery):
    """Отправить отчёт по складу немедленно (для тестирования)"""
    if not await check_main_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return

    await callback.answer("📩 Отправляю отчёт...", show_alert=True)

    scheduler = SchedulerService(callback.bot)
    sent_count = await scheduler.send_report_now(REPORT_POSITIONS)

    # 🔧 ИСПРАВЛЕНО: Проверяем что sent_count не None
    if sent_count is None:
        sent_count = 0

    await callback.message.answer(
        f"✅ <b>Отчёт отправлен</b>\n\n"
        f"📩 Получателей: {sent_count}\n"
        f"👥 Должности: {', '.join(REPORT_POSITIONS)}",
        parse_mode="HTML"
    )