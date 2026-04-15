from aiogram import Router, F
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery
from database.repositories.vehicle_repo import VehicleRepository
from database.session import async_session
from keyboards.main_menu_inline import get_main_menu_keyboard
from keyboards.statistic_kb import get_statistic_kb

statistic_router = Router()

# ==================== СТАТИСТИКА И ОБНОВЛЕНИЕ ====================

@statistic_router.callback_query(F.data == "stock_stats")
async def handle_stock_stats(callback: CallbackQuery, state: FSMContext):
    """Статистика по складу"""
    await callback.answer()

    async with async_session() as session:
        repo = VehicleRepository(session)
        stats = await repo.get_sync_stats()
    total = stats['total_vehicles']
    sale = stats['in_sale']
    not_sale = total - sale
    incontent = stats['inContent']
    inrepair = stats['inRepair']
    inpresalepreparation = stats['inPresalePreparation']
    inreserve = stats['inReserve']
    inlogistics = stats['inLogistics']
    inlegal = stats['inLegal']
    inproblems = stats['inProblems']
    cars_await = not_sale - incontent - inrepair - inpresalepreparation - inreserve - inlogistics - inlegal - inproblems

    text = (
        "📊 <b>Статистика склада</b>\n\n"
        f"🚗 <b>Всего автомобилей:</b> {total}\n"
        f"✅ <b>В продаже:</b> {sale}\n"
        f"❌ <b>Не в продаже</b> {not_sale}\n"
        f"📸 <b>Подготовка контента:</b> {incontent}\n"
        f"🔧 <b>Ремонт:</b> {inrepair}\n"
        f"⚙️ <b>Подготовка:</b> {inpresalepreparation}\n"
        f"🔒 <b>Резерв:</b> {inreserve}\n"
        f"🛤 <b>Логистика:</b> {inlogistics}\n"
        f"🚨 <b>Юридические проблемы:</b> {inlegal}\n"
        f"🧾 <b>Прочие проблемы:</b> {inproblems}\n\n"
        f"❗️ <b>На складе без поставленных задач:</b> {cars_await}\n\n"
        
        
        
        f"🔄 <b>Последняя синхронизация:</b> {stats['last_sync'].strftime('%d.%m.%Y %H:%M') if stats['last_sync'] else 'Никогда'}\n"
    )

    await callback.message.answer(text=text,
        parse_mode=ParseMode.HTML,
                                  reply_markup=await get_statistic_kb(incontent, inrepair, inpresalepreparation,
                                                                      inreserve, inlogistics, inlegal, inproblems)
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