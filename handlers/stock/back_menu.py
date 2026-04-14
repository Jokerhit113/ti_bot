from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from keyboards.main_menu_inline import get_main_menu_keyboard
from keyboards.stock_keyboard import get_vehicles_keyboard, get_models_keyboard, get_brands_keyboard
from states import NavigationState

back_menu_router = Router()
# ==================== НАВИГАЦИЯ НАЗАД ====================

@back_menu_router.callback_query(F.data == "menu_back")
async def handle_menu_back(callback: CallbackQuery, state: FSMContext):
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


@back_menu_router.callback_query(F.data.startswith("models_list:"))
async def handle_models_list(callback: CallbackQuery, state: FSMContext):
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


@back_menu_router.callback_query(F.data.startswith("vehicles_list:"))
async def handle_vehicles_list(callback: CallbackQuery, state: FSMContext):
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


@back_menu_router.callback_query(F.data.startswith("brands_list"))
async def handle_brands_list(callback: CallbackQuery, state: FSMContext):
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