# handlers/stock.py
import logging
import json
from aiogram import Router, F, types
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select, func, distinct
from database.session import async_session
from database.models import Vehicle
from handlers.captions import get_caption_stock_car
from keyboards.inline import (
    get_main_menu_keyboard,
    get_brands_keyboard,
    get_models_keyboard,
    get_vehicles_keyboard,
    get_vehicle_details_keyboard,
    get_back_keyboard
)
from states import NavigationState, SearchState

logger = logging.getLogger(__name__)
router = Router()


# ==================== ГЛАВНОЕ МЕНЮ ====================

@router.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    """Команда /start — главное меню"""
    await state.clear()
    await message.answer(
        "👋 <b>Привет! Я бот для работы с МАХ Poster</b>\n\n"
        "Выберите действие:",
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "menu_main")
async def handle_main_menu(callback: types.CallbackQuery, state: FSMContext):
    """Возврат в главное меню"""
    await state.clear()
    await callback.message.edit_text(
        "🏠 <b>Главное меню</b>\n\nВыберите действие:",
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


# ==================== КАТАЛОГ АВТОМОБИЛЕЙ ====================

@router.callback_query(F.data == "stock_catalog")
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


@router.callback_query(F.data.startswith("brands_page:"))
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


@router.callback_query(F.data.startswith("brand_select:"))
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


@router.callback_query(F.data.startswith("models_page:"))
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


@router.callback_query(F.data.startswith("model_select:"))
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


@router.callback_query(F.data.startswith("vehicles_page:"))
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


@router.callback_query(F.data.startswith("vehicle_details:"))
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


# ==================== НАВИГАЦИЯ НАЗАД ====================

@router.callback_query(F.data == "menu_back")
async def handle_menu_back(callback: types.CallbackQuery, state: FSMContext):
    """Кнопка Назад — универсальный обработчик"""
    current_state = await state.get_state()
    data = await state.get_data()

    if current_state == NavigationState.vehicle_details.state:
        # Возврат к автомобилям
        brand = data.get("brand", "")
        model = data.get("model", "")
        vehicles = data.get("vehicles", [])
        await state.set_state(NavigationState.vehicles_list)
        await callback.message.edit_text(
            f"🔹 <b>{brand} {model}</b>\n\nВыберите автомобиль:",
            reply_markup=get_vehicles_keyboard(brand, model, vehicles, page=0),
            parse_mode="HTML"
        )
    elif current_state == NavigationState.vehicles_list.state:
        # Возврат к моделям
        brand = data.get("brand", "")
        models = data.get("models", [])
        await state.set_state(NavigationState.models_list)
        await callback.message.edit_text(
            f"🚙 <b>Марка: {brand}</b>\n\nВыберите модель:",
            reply_markup=get_models_keyboard(brand, models, page=0),
            parse_mode="HTML"
        )
    elif current_state == NavigationState.models_list.state:
        # Возврат к маркам
        brands = data.get("brands", [])
        await state.set_state(NavigationState.brands_list)
        await callback.message.edit_text(
            "🚗 <b>Выберите марку автомобиля:</b>",
            reply_markup=get_brands_keyboard(brands, page=0),
            parse_mode="HTML"
        )
    else:
        # Возврат в главное меню
        await state.clear()
        await callback.message.edit_text(
            "🏠 <b>Главное меню</b>\n\nВыберите действие:",
            reply_markup=get_main_menu_keyboard(),
            parse_mode="HTML"
        )

    await callback.answer()


@router.callback_query(F.data.startswith("models_list:"))
async def handle_models_list(callback: types.CallbackQuery, state: FSMContext):
    """Возврат к списку моделей"""
    brand = callback.data.split(":")[1]
    data = await state.get_data()
    models = data.get("models", [])

    await state.set_state(NavigationState.models_list)
    await callback.message.edit_text(
        f"🚙 <b>Марка: {brand}</b>\n\nВыберите модель:",
        reply_markup=get_models_keyboard(brand, models, page=0),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("vehicles_list:"))
async def handle_vehicles_list(callback: types.CallbackQuery, state: FSMContext):
    """Возврат к списку автомобилей"""
    parts = callback.data.split(":")
    brand = parts[1]
    model = parts[2]
    data = await state.get_data()
    vehicles = data.get("vehicles", [])

    await state.set_state(NavigationState.vehicles_list)
    await callback.message.edit_text(
        f"🔹 <b>{brand} {model}</b>\n\nВыберите автомобиль:",
        reply_markup=get_vehicles_keyboard(brand, model, vehicles, page=0),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("brands_list"))
async def handle_brands_list(callback: types.CallbackQuery, state: FSMContext):
    """Возврат к списку марок"""
    data = await state.get_data()
    brands = data.get("brands", [])

    await state.set_state(NavigationState.brands_list)
    await callback.message.edit_text(
        "🚗 <b>Выберите марку автомобиля:</b>",
        reply_markup=get_brands_keyboard(brands, page=0),
        parse_mode="HTML"
    )
    await callback.answer()


# ==================== ПОИСК ПО VIN ====================

@router.callback_query(F.data == "stock_search_vin")
async def handle_search_vin(callback: types.CallbackQuery, state: FSMContext):
    """Запрос последних 4 цифр VIN"""
    await callback.answer()
    await state.set_state(SearchState.vin_input)

    await callback.message.edit_text(
        "🔍 <b>Поиск по VIN</b>\n\n"
        "Введите <b>последние 4 цифры VIN</b> кода:\n\n"
        "Пример: <code>1234</code> или <code>A123</code>",
        reply_markup=get_back_keyboard(),
        parse_mode="HTML"
    )


@router.message(SearchState.vin_input)
async def handle_vin_input(message: types.Message, state: FSMContext):
    """Обработка ввода последних 4 цифр VIN"""
    vin_last4 = message.text.strip().upper()

    # Валидация
    if len(vin_last4) != 4 or not vin_last4.isalnum():
        await message.answer(
            "❌ <b>Ошибка</b>\n\n"
            "Введите ровно <b>4 символа</b> (цифры или латинские буквы).\n\n"
            "Пример: <code>A123</code> или <code>1234</code>",
            reply_markup=get_back_keyboard(),
            parse_mode="HTML"
        )
        return

    await message.answer("🔍 Ищу автомобили...")

    async with async_session() as session:
        from sqlalchemy import func
        stmt = select(Vehicle).where(
            func.lower(func.substr(Vehicle.vin, -4)) == vin_last4.lower()
        ).order_by(Vehicle.created_at.desc())

        result = await session.execute(stmt)
        vehicles = result.scalars().all()

    if not vehicles:
        await message.answer(
            f"❌ <b>Не найдено</b>\n\n"
            f"Автомобилей с VIN, оканчивающимся на <code>{vin_last4}</code>, не найдено.",
            reply_markup=get_back_keyboard(),
            parse_mode="HTML"
        )
        await state.clear()
        return

    if len(vehicles) == 1:
        # Один авто — сразу показываем
        await show_vehicle_details_msg(message, vehicles[0], state)
    else:
        # Несколько — показываем список
        await show_vin_search_results(message, vehicles, vin_last4, state)

    await state.clear()


async def show_vin_search_results(message: types.Message, vehicles: list, vin_last4: str, state: FSMContext):
    """Показать результаты поиска по VIN"""
    text = (
        f"✅ <b>Найдено автомобилей: {len(vehicles)}</b>\n\n"
        f"VIN оканчивается на: <code>{vin_last4}</code>\n\n"
        "Выберите автомобиль:"
    )

    builder = InlineKeyboardBuilder()

    for v in vehicles:
        vin_full_last4 = v.vin[-4:] if v.vin and len(v.vin) >= 4 else "????"
        builder.row(
            InlineKeyboardButton(
                text=f"🔹 {v.brand} {v.model} ({v.year}) — VIN: {vin_full_last4}",
                callback_data=f"vehicle_details:{v.id}"
            )
        )

    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="menu_back"),
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu_main")
    )

    await message.answer(
        text,
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )


async def show_vehicle_details_msg(message: types.Message, vehicle: Vehicle, state: FSMContext):
    """Показать детали автомобиля (для прямого показа из поиска)"""

    description = get_caption_stock_car(vehicle)

    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="menu_back"),
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu_main")
    )

    if vehicle.first_photo:
        try:
            await message.answer_photo(
                photo=vehicle.first_photo,
                caption=description,
                reply_markup=builder.as_markup(),
                parse_mode="HTML"
            )
        except Exception as e:
            logger.warning(f"Не удалось отправить фото: {e}")
            await message.answer(
                description,
                reply_markup=builder.as_markup(),
                parse_mode="HTML"
            )
    else:
        await message.answer(
            description,
            reply_markup=builder.as_markup(),
            parse_mode="HTML"
        )


# ==================== СТАТИСТИКА И ОБНОВЛЕНИЕ ====================

@router.callback_query(F.data == "stock_stats")
async def handle_stock_stats(callback: types.CallbackQuery, state: FSMContext):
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


@router.callback_query(F.data == "stock_refresh")
async def handle_stock_refresh(callback: types.CallbackQuery, state: FSMContext):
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