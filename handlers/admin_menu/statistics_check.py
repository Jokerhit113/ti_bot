# handlers/statistics_check.py
from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from sqlalchemy import select, func
from database.session import async_session
from database.models import Vehicle
from handlers.core.captions import get_caption_stock_car
from keyboards.main_menu_inline import get_vehicle_details_keyboard
from keyboards.statistic_kb import (
    get_statistic_kb,
    get_vehicles_list_keyboard,
    get_vehicle_detail_keyboard
)
from setting import MAIN_ADMIN_ID

statistics_check_router = Router()

# Маппинг статусов (как хранятся в БД)
STATUS_DB_MAP = {
    "content_preparation": "📸 Подготовка контента",
    "repair": "🔧 Ремонт",
    "preparation": "⚙️ Подготовка",
    "reserve": "🔒 Резерв",
    "logistics": "🛤 Логистика",
    "legal": "🚨 Юридические проблемы",
    "problems": "🧾 Прочие проблемы",
}

# Обратный маппинг (для запросов)
STATUS_REVERSE_MAP = {v: k for k, v in STATUS_DB_MAP.items()}

PAGE_SIZE = 10  # Количество авто на странице


# @statistics_check_router.callback_query(F.data == "show_statistics")
# async def show_statistics(callback: types.CallbackQuery, state: FSMContext):
#     """Показать статистику по статусам"""
#     await callback.answer()
#
#     async with async_session() as session:
#         # Получаем количество авто по каждому статусу
#         stmt = select(
#             Vehicle.status,
#             func.count(Vehicle.id).label('count')
#         ).group_by(Vehicle.status)
#
#         result = await session.execute(stmt)
#         status_counts = {row.status: row.count for row in result.all()}
#
#     # Формируем текст статистики
#     text = "📊 <b>Статистика по статусам</b>\n\n"
#
#     for status_key, status_name in STATUS_DB_MAP.items():
#         count = status_counts.get(status_key, 0)
#         if count > 0:  # Показываем только статусы с авто
#             text += f"{status_name}: <b>{count}</b>\n"
#
#     if not any(status_counts.get(k, 0) > 0 for k in STATUS_DB_MAP):
#         text += "⚠️ Нет автомобилей в работе"
#
#     await callback.message.edit_text(
#         text,
#         reply_markup=await get_statistic_kb(
#             incontent=status_counts.get('content_preparation', 0),
#             inrepair=status_counts.get('repair', 0),
#             inpresalepreparation=status_counts.get('preparation', 0),
#             inreserve=status_counts.get('reserve', 0),
#             inlogistics=status_counts.get('logistics', 0),
#             inlegal=status_counts.get('legal', 0),
#             inproblems=status_counts.get('problems', 0)
#         ),
#         parse_mode="HTML"
#     )


@statistics_check_router.callback_query(F.data.startswith("statistic:"))
async def handle_status_select(callback: types.CallbackQuery, state: FSMContext):
    """Выбор статуса — показать список автомобилей кнопками"""
    status_key = callback.data.split(":")[1]
    status_name = STATUS_DB_MAP.get(status_key, "Неизвестный статус")

    await callback.answer()

    async with async_session() as session:
        # Получаем автомобили по статусу
        stmt = select(Vehicle).where(Vehicle.status == status_name).order_by(Vehicle.created_at.desc())
        result = await session.execute(stmt)
        vehicles = result.scalars().all()

    if not vehicles:
        await callback.message.answer(text=f"⚠️ Нет автомобилей в статусе '{status_name}'")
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
            "first_photo": v.first_photo,
            "status": v.status
        }
        for v in vehicles
    ]

    await state.update_data(
        status_key=status_key,
        status_name=status_name,
        vehicles=vehicles_data,
        current_page=0
    )

    # Показываем первую страницу кнопок
    await show_vehicles_buttons(callback, state, page=0)


async def show_vehicles_buttons(callback: types.CallbackQuery, state: FSMContext, page: int):
    """Показать страницу с кнопками автомобилей"""
    data = await state.get_data()
    vehicles = data.get("vehicles", [])
    status_name = data.get("status_name", "")
    status_key = data.get("status_key", "")

    # Пагинация
    total_pages = (len(vehicles) + PAGE_SIZE - 1) // PAGE_SIZE
    start = page * PAGE_SIZE
    end = start + PAGE_SIZE
    vehicles_page = vehicles[start:end]

    # Формируем текст
    text = f"📂 <b>{status_name}</b>\n\n"
    text += f"📄 Страница {page + 1} из {max(1, total_pages)}\n"
    text += f"🚗 Всего: {len(vehicles)}\n\n"
    text += "Выберите автомобиль:"

    # Создаём клавиатуру с кнопками-автомобилями
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    builder = InlineKeyboardBuilder()

    for i, v in enumerate(vehicles_page, start + 1):
        # Короткое название для кнопки (макс 50 символов)
        btn_text = f"{i}. {v['brand']} {v['model']} ({v['year']})"
        if len(btn_text) > 50:
            btn_text = f"{i}. {v['brand']} {v['model'][:30]}... ({v['year']})"

        builder.button(
            text=btn_text,
            callback_data=f"vehicle_detail:{v['id']}:{status_key}"
        )

    # Пагинация (по 2 кнопки в ряд)
    builder.adjust(1)

    # Кнопки навигации
    nav_builder = InlineKeyboardBuilder()

    if page > 0:
        nav_builder.button(text="⬅️ Назад", callback_data=f"vehicles_page:{status_key}:{page - 1}")

    if page < total_pages - 1:
        nav_builder.button(text="Вперёд ➡️", callback_data=f"vehicles_page:{status_key}:{page + 1}")

    nav_builder.button(text="🔙 К статусам", callback_data="stock_stats")
    nav_builder.adjust(2)

    # Объединяем клавиатуры
    builder.attach(nav_builder)

    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )


@statistics_check_router.callback_query(F.data.startswith("vehicles_page:"))
async def handle_vehicles_page(callback: types.CallbackQuery, state: FSMContext):
    """Переключение страницы списка автомобилей"""
    parts = callback.data.split(":")
    status_key = parts[1]
    page = int(parts[2])

    await callback.answer()
    await show_vehicles_buttons(callback, state, page)


@statistics_check_router.callback_query(F.data.startswith("vehicle_detail:"))
async def handle_vehicle_detail(callback: types.CallbackQuery, state: FSMContext):
    """Показать детали автомобиля — ОТПРАВКА ФОТО + ИНФО"""
    parts = callback.data.split(":")
    vehicle_id = int(parts[1])
    status_key = parts[2] if len(parts) > 2 else "content_preparation"

    await callback.answer()

    async with async_session() as session:
        stmt = select(Vehicle).where(Vehicle.id == vehicle_id)
        result = await session.execute(stmt)
        vehicle = result.scalar_one_or_none()

    if not vehicle:
        await callback.message.edit_text(
            "❌ <b>Автомобиль не найден</b>",
            parse_mode="HTML",
            reply_markup=types.InlineKeyboardMarkup(
                inline_keyboard=[[types.InlineKeyboardButton(text="🔙 Назад", callback_data="stock_stats")]]
            )
        )
        return

    # Формируем описание
    mileage_text = f"{vehicle.mileage:,} км" if vehicle.mileage else "Не указан"
    price_text = f"{vehicle.price:,} ₽" if vehicle.price else "Не указана"
    acquisition_date = vehicle.acquisition_date[:10] if vehicle.acquisition_date else "Не указано"

    description = get_caption_stock_car(vehicle)

    # Сохраняем VIN для поиска по фото
    await state.update_data(current_vin=vehicle.vin)

    # Отправляем фото с описанием (как при поиске по VIN)
    if vehicle.first_photo:
        try:
            await callback.message.delete()  # Удаляем сообщение со списком
            await callback.message.answer_photo(
                photo=vehicle.first_photo,
                caption=description,
                parse_mode="HTML",
                reply_markup=await get_vehicle_details_keyboard()
            )
        except Exception as e:
            # Если ошибка с фото — отправляем текстом
            await callback.message.edit_text(
                description,
                reply_markup=await get_vehicle_details_keyboard(),
                parse_mode="HTML"
            )
    else:
        await callback.message.edit_text(
            description,
            reply_markup=await get_vehicle_details_keyboard(),
            parse_mode="HTML"
        )