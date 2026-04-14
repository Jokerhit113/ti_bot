import logging

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select

from database.models import Vehicle
from database.session import async_session
from handlers.core.captions import get_caption_stock_car
from keyboards.stock_keyboard import get_back_keyboard
from states import SearchState

search_to_vin_router = Router()
logger = logging.getLogger(__name__)


# ==================== ПОИСК ПО VIN ====================

@search_to_vin_router.callback_query(F.data == "stock_search_vin")
async def handle_search_vin(callback: CallbackQuery, state: FSMContext):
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


@search_to_vin_router.message(SearchState.vin_input)
async def handle_vin_input(message: Message, state: FSMContext):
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


async def show_vin_search_results(message: Message, vehicles: list, vin_last4: str, state: FSMContext):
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


async def show_vehicle_details_msg(message: Message, vehicle: Vehicle, state: FSMContext):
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