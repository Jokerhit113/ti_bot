from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from database.session import async_session
from keyboards.main_menu_inline import get_main_menu_keyboard

statistic_router = Router()

# ==================== СТАТИСТИКА И ОБНОВЛЕНИЕ ====================

@statistic_router.callback_query(F.data == "stock_stats")
async def handle_stock_stats(callback: CallbackQuery, state: FSMContext):
    """Статистика по складу"""
    await callback.answer()

    async with async_session() as session:
        from database.repositories.vehicle_repo import VehicleRepository
        repo = VehicleRepository(session)
        stats = await repo.get_sync_stats()

    text = (
        "📊 <b>Статистика склада</b>\n\n"
        f"🚗 <b>Всего автомобилей:</b> {stats['total_vehicles']}\n"
        f"✅ <b>В продаже:</b> {stats['in_sale']}\n"
        f"🔄 <b>Последняя синхронизация:</b> {stats['last_sync'].strftime('%d.%m.%Y %H:%M') if stats['last_sync'] else 'Никогда'}\n"
    )

    await callback.message.edit_text(
        text,
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML"
    )


@statistic_router.callback_query(F.data == "stock_refresh")
async def handle_stock_refresh(callback: CallbackQuery, state: FSMContext):
    """Принудительная синхронизация"""
    await callback.answer("🔄 Начинаю синхронизацию...")

    from services.sync_service import SyncService
    from setting import MAXPOSTER_TOKEN

    sync = SyncService(api_token=MAXPOSTER_TOKEN)
    stats = await sync.sync_once()
    await sync.stop()

    text = (
        "✅ <b>Синхронизация завершена</b>\n\n"
        f"📦 <b>Всего:</b> {stats['total']}\n"
        f"➕ <b>Добавлено:</b> {stats['added']}\n"
        f"🔄 <b>Обновлено:</b> {stats['updated']}\n"
        f"❌ <b>Ошибок:</b> {stats['errors']}\n"
        f"⏱️ <b>Время:</b> {stats['duration']:.2f}s\n"
    )

    await callback.message.edit_text(
        text,
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML"
    )