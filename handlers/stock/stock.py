# handlers/stock.py
import logging
from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from sqlalchemy import select, distinct
from database.session import async_session
from database.models import Vehicle
from handlers.core.captions import get_caption_stock_car
from keyboards.main_menu_inline import get_main_menu_keyboard, get_vehicle_details_keyboard
from keyboards.stock_keyboard import get_brands_keyboard, get_models_keyboard, get_vehicles_keyboard, get_back_keyboard
from states import NavigationState

logger = logging.getLogger(__name__)
stock_router = Router()

# ==================== КАТАЛОГ АВТОМОБИЛЕЙ ====================

@stock_router.callback_query(F.data == "stock_catalog")
async def handle_stock_catalog(callback: types.CallbackQuery, state: FSMContext):
    """Показать список марок"""
    await callback.answer()

    async with async_session() as session:
        stmt = select(distinct(Vehicle.brand)).where(
            Vehicle.brand != "Не указано"
        ).order_by(Vehicle.brand)
        result = await session.execute(stmt)
        brands = [row[0] for row in result.all()]

    if not brands:
        await callback.message.edit_text(
            "⚠️ <b>Нет данных в базе</b>\n\nДождитесь синхронизации",
            parse_mode="HTML",
            reply_markup=get_main_menu_keyboard()
        )
        return

    # Сохраняем данные в FSM
    await state.update_data(brands=brands)
    await state.set_state(NavigationState.brands_list)

    await callback.message.edit_text(
        "🚗 <b>Выберите марку автомобиля:</b>",
        reply_markup=get_brands_keyboard(brands, page=0),
        parse_mode="HTML"
    )


@stock_router.callback_query(F.data.startswith("brands_page:"))
async def handle_brands_page(callback: types.CallbackQuery, state: FSMContext):
    """Пагинация марок"""
    page = int(callback.data.split(":")[1])
    data = await state.get_data()
    brands = data.get("brands", [])

    await callback.message.edit_text(
        "🚗 <b>Выберите марку автомобиля:</b>",
        reply_markup=get_brands_keyboard(brands, page=page),
        parse_mode="HTML"
    )
    await callback.answer()


@stock_router.callback_query(F.data.startswith("brand_select:"))
async def handle_brand_select(callback: types.CallbackQuery, state: FSMContext):
    """Выбор марки — показать модели"""
    brand = callback.data.split(":", 1)[1]
    await callback.answer()

    async with async_session() as session:
        stmt = select(distinct(Vehicle.model)).where(
            Vehicle.brand == brand,
            Vehicle.model != "Не указано"
        ).order_by(Vehicle.model)
        result = await session.execute(stmt)
        models = [row[0] for row in result.all()]

    if not models:
        await callback.message.edit_text(
            f"⚠️ <b>Нет моделей для {brand}</b>",
            parse_mode="HTML",
            reply_markup=get_back_keyboard()
        )
        return

    # Сохраняем данные в FSM
    await state.update_data(brand=brand, models=models)
    await state.set_state(NavigationState.models_list)

    await callback.message.edit_text(
        f"🚙 <b>Марка: {brand}</b>\n\nВыберите модель:",
        reply_markup=get_models_keyboard(brand, models, page=0),
        parse_mode="HTML"
    )


@stock_router.callback_query(F.data.startswith("models_page:"))
async def handle_models_page(callback: types.CallbackQuery, state: FSMContext):
    """Пагинация моделей"""
    parts = callback.data.split(":")
    brand = parts[1]
    page = int(parts[2])
    data = await state.get_data()
    models = data.get("models", [])

    await callback.message.edit_text(
        f"🚙 <b>Марка: {brand}</b>\n\nВыберите модель:",
        reply_markup=get_models_keyboard(brand, models, page=page),
        parse_mode="HTML"
    )
    await callback.answer()


@stock_router.callback_query(F.data.startswith("model_select:"))
async def handle_model_select(callback: types.CallbackQuery, state: FSMContext):
    """Выбор модели — показать автомобили"""
    parts = callback.data.split(":", 2)
    brand = parts[1]
    model = parts[2]
    await callback.answer()

    async with async_session() as session:
        stmt = select(Vehicle).where(
            Vehicle.brand == brand,
            Vehicle.model == model
        ).order_by(Vehicle.created_at.desc())
        result = await session.execute(stmt)
        vehicles = result.scalars().all()

    if not vehicles:
        await callback.message.edit_text(
            f"⚠️ <b>Нет автомобилей {brand} {model}</b>",
            parse_mode="HTML",
            reply_markup=get_back_keyboard()
        )
        return

    # Сохраняем данные в FSM
    vehicles_data = [
        {"id": v.id, "vin": v.vin, "year": v.year, "status": v.status, "modification": v.modification}
        for v in vehicles
    ]
    await state.update_data(model=model, vehicles=vehicles_data)
    await state.set_state(NavigationState.vehicles_list)

    await callback.message.edit_text(
        f"🔹 <b>{brand} {model}</b>\n\nВыберите автомобиль:",
        reply_markup=get_vehicles_keyboard(brand, model, vehicles_data, page=0),
        parse_mode="HTML"
    )


@stock_router.callback_query(F.data.startswith("vehicles_page:"))
async def handle_vehicles_page(callback: types.CallbackQuery, state: FSMContext):
    """Пагинация автомобилей"""
    parts = callback.data.split(":")
    brand = parts[1]
    model = parts[2]
    page = int(parts[3])
    data = await state.get_data()
    vehicles = data.get("vehicles", [])

    await callback.message.edit_text(
        f"🔹 <b>{brand} {model}</b>\n\nВыберите автомобиль:",
        reply_markup=get_vehicles_keyboard(brand, model, vehicles, page=page),
        parse_mode="HTML"
    )
    await callback.answer()


@stock_router.callback_query(F.data.startswith("vehicle_details:"))
async def handle_vehicle_details(callback: types.CallbackQuery, state: FSMContext):
    """Показать детали автомобиля"""
    vehicle_id = int(callback.data.split(":")[1])
    await callback.answer()

    async with async_session() as session:
        stmt = select(Vehicle).where(Vehicle.id == vehicle_id)
        result = await session.execute(stmt)
        vehicle = result.scalar_one_or_none()

    if not vehicle:
        await callback.message.edit_text(
            "❌ <b>Автомобиль не найден</b>",
            parse_mode="HTML",
            reply_markup=get_main_menu_keyboard()
        )
        return

    # Сохраняем данные для кнопки назад
    await state.update_data(brand=vehicle.brand, model=vehicle.model)
    await state.set_state(NavigationState.vehicle_details)

    # Формируем описание
    description = get_caption_stock_car(vehicle)

    if vehicle.first_photo:
        try:
            await callback.message.edit_media(
                media=types.InputMediaPhoto(
                    media=vehicle.first_photo,
                    caption=description,
                    parse_mode="HTML"
                ),
                reply_markup=get_vehicle_details_keyboard(vehicle.brand, vehicle.model)
            )
        except Exception as e:
            logger.warning(f"Не удалось отправить фото: {e}")
            await callback.message.edit_text(
                description,
                reply_markup=get_vehicle_details_keyboard(vehicle.brand, vehicle.model),
                parse_mode="HTML"
            )
    else:
        await callback.message.edit_text(
            description,
            reply_markup=get_vehicle_details_keyboard(vehicle.brand, vehicle.model),
            parse_mode="HTML"
        )