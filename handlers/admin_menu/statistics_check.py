# handlers/statistics.py
from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from sqlalchemy import select, func
from database.session import async_session
from database.models import Vehicle
from database.repositories.vehicle_repo import VehicleRepository
from keyboards.statistic_kb import (
    get_statistic_kb,
    get_vehicles_list_keyboard,
    get_vehicle_detail_keyboard
)

statistics_check_router = Router()

# Маппинг кодов статусов
STATUS_MAP = {
    "1": "📸 Подготовка контента",
    "2": "🔧 Ремонт",
    "3": "⚙️ Подготовка",
    "4": "🔒 Резерв",
    "5": "🛤 Логистика",
    "6": "🚨 Юридические проблемы",
    "7": "🧾 Прочие проблемы",
}

# Маппинг для запроса в БД (как статусы хранятся в БД)
STATUS_DB_MAP = {
    "1": "📸 Подготовка контента",
    "2": "🔧 Ремонт",
    "3": "⚙️ Подготовка",
    "4": "🔒 Резерв",
    "5": "🛤 Логистика",
    "6": "🚨 Юридические проблемы",
    "7": "🧾 Прочие проблемы",
}

PAGE_SIZE = 10  # Количество авто на странице


@statistics_check_router.callback_query(F.data == "show_statistics")
async def show_statistics(callback: types.CallbackQuery, state: FSMContext):
    """Показать статистику по статусам"""
    await callback.answer()

    async with async_session() as session:
        # Получаем количество авто по каждому статусу
        stmt = select(
            Vehicle.status,
            func.count(Vehicle.id).label('count')
        ).group_by(Vehicle.status)

        result = await session.execute(stmt)
        status_counts = {row.status: row.count for row in result.all()}

    # Формируем текст статистики
    text = "📊 <b>Статистика по статусам</b>\n\n"
    text += f"📸 Подготовка контента: <b>{status_counts.get('📸 Подготовка контента', 0)}</b>\n"
    text += f"🔧 Ремонт: <b>{status_counts.get('🔧 Ремонт', 0)}</b>\n"
    text += f"⚙️ Подготовка: <b>{status_counts.get('⚙️ Подготовка', 0)}</b>\n"
    text += f"🔒 Резерв: <b>{status_counts.get('🔒 Резерв', 0)}</b>\n"
    text += f"🛤 Логистика: <b>{status_counts.get('🛤 Логистика', 0)}</b>\n"
    text += f"🚨 Юридические проблемы: <b>{status_counts.get('🚨 Юридические проблемы', 0)}</b>\n"
    text += f"🧾 Прочие проблемы: <b>{status_counts.get('🧾 Прочие проблемы', 0)}</b>\n"

    await callback.message.edit_text(
        text,
        reply_markup=await get_statistic_kb(
            incontent=status_counts.get('📸 Подготовка контента', 0),
            inrepair=status_counts.get('🔧 Ремонт', 0),
            inpresalepreparation=status_counts.get('⚙️ Подготовка', 0),
            inreserve=status_counts.get('🔒 Резерв', 0),
            inlogistics=status_counts.get('🛤 Логистика', 0),
            inlegal=status_counts.get('🚨 Юридические проблемы', 0),
            inproblems=status_counts.get('🧾 Прочие проблемы', 0)
        ),
        parse_mode="HTML"
    )


@statistics_check_router.callback_query(F.data.startswith("statistic:"))
async def handle_status_select(callback: types.CallbackQuery, state: FSMContext):
    """Выбор статуса — показать список автомобилей"""
    status_code = callback.data.split(":")[1]
    status_name = STATUS_MAP.get(status_code, "Неизвестный статус")

    await callback.answer()

    async with async_session() as session:
        # Получаем автомобили по статусу
        stmt = select(Vehicle).where(Vehicle.status == status_name).order_by(Vehicle.created_at.desc())
        result = await session.execute(stmt)
        vehicles = result.scalars().all()

    if not vehicles:
        await callback.message.answer(text=f"⚠️ Нет автомобилей в выбранной категории {status_name}")
        return

    # Сохраняем данные в состояние для пагинации
    vehicles_data = [
        {
            "id": v.id,
            "brand": v.brand,
            "model": v.model,
            "year": v.year,
            "vin": v.vin,
            "price": v.price,
            "mileage": v.mileage,
            "first_photo": v.first_photo
        }
        for v in vehicles
    ]

    await state.update_data(
        status_code=status_code,
        status_name=status_name,
        vehicles=vehicles_data,
        current_page=0
    )

    # Показываем первую страницу
    await show_vehicles_page(callback, state, page=0)


async def show_vehicles_page(callback: types.CallbackQuery, state: FSMContext, page: int):
    """Показать страницу списка автомобилей"""
    data = await state.get_data()
    vehicles = data.get("vehicles", [])
    status_name = data.get("status_name", "")
    status_code = data.get("status_code", "1")

    # Пагинация
    total_pages = (len(vehicles) + PAGE_SIZE - 1) // PAGE_SIZE
    start = page * PAGE_SIZE
    end = start + PAGE_SIZE
    vehicles_page = vehicles[start:end]

    # Формируем текст
    text = f"📂 <b>{status_name}</b>\n\n"
    text += f"📄 Страница {page + 1} из {total_pages}\n"
    text += f"🚗 Всего: {len(vehicles)}\n\n"

    for i, v in enumerate(vehicles_page, start + 1):
        price_str = f"{v['price']:,} ₽" if v['price'] else "Нет цены"
        text += f"{i}. <b>{v['brand']} {v['model']}</b> ({v['year']})\n"
        text += f"   VIN: <code>{v['vin'][-4:]}</code> | {price_str}\n\n"

    await callback.message.edit_text(
        text,
        reply_markup=await get_vehicles_list_keyboard(status_code, page, total_pages),
        parse_mode="HTML"
    )


@statistics_check_router.callback_query(F.data.startswith("vehicles_page:"))
async def handle_vehicles_page(callback: types.CallbackQuery, state: FSMContext):
    """Переключение страницы списка автомобилей"""
    parts = callback.data.split(":")
    status_code = parts[1]
    page = int(parts[2])

    await callback.answer()
    await show_vehicles_page(callback, state, page)


@statistics_check_router.callback_query(F.data.startswith("vehicle_detail:"))
async def handle_vehicle_detail(callback: types.CallbackQuery, state: FSMContext):
    """Показать детали автомобиля"""
    vehicle_id = int(callback.data.split(":")[1])
    data = await state.get_data()
    status_code = data.get("status_code", "1")

    await callback.answer()

    async with async_session() as session:
        stmt = select(Vehicle).where(Vehicle.id == vehicle_id)
        result = await session.execute(stmt)
        vehicle = result.scalar_one_or_none()

    if not vehicle:
        await callback.message.edit_text(
            "❌ <b>Автомобиль не найден</b>",
            parse_mode="HTML",
            reply_markup=await get_vehicles_list_keyboard(status_code)
        )
        return

    # Формируем описание
    mileage_text = f"{vehicle.mileage:,} км" if vehicle.mileage else "Не указан"
    price_text = f"{vehicle.price:,} ₽" if vehicle.price else "Не указана"

    description = (
        f"🚗 <b>{vehicle.brand} {vehicle.model}</b> ({vehicle.year})\n\n"
        f"🏷️ <b>Статус:</b> {vehicle.status}\n"
        f"🔢 <b>VIN:</b> <code>{vehicle.vin}</code>\n"
        f"📏 <b>Пробег:</b> {mileage_text}\n"
        f"💰 <b>Цена:</b> {price_text}\n"
        f"📅 <b>Поступление:</b> {vehicle.acquisition_date[:10] if vehicle.acquisition_date else 'Не указано'}\n"
        f"⏱️ <b>На складе:</b> {vehicle.days_on_stock} дн.\n"
        f"📝 <b>Заметки:</b> {vehicle.notice if vehicle.notice else 'Нет'}"
    )

    # Сохраняем VIN для поиска по фото
    await state.update_data(current_vin=vehicle.vin)

    if vehicle.first_photo:
        try:
            await callback.message.edit_media(
                media=types.InputMediaPhoto(
                    media=vehicle.first_photo,
                    caption=description,
                    parse_mode="HTML"
                ),
                reply_markup=await get_vehicle_detail_keyboard(status_code)
            )
        except Exception as e:
            await callback.message.edit_text(
                description,
                reply_markup=await get_vehicle_detail_keyboard(status_code),
                parse_mode="HTML"
            )
    else:
        await callback.message.edit_text(
            description,
            reply_markup=await get_vehicle_detail_keyboard(status_code),
            parse_mode="HTML"
        )