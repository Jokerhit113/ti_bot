# keyboards/main_menu_inline.py
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from typing import List


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Главное меню бота"""
    builder = InlineKeyboardBuilder()
    builder.button(text="#️⃣ Сверка номера ДВС", callback_data="tusk_engine_number")
    builder.button(text="📍 Текущие Задачи", callback_data="current_tasks")
    builder.button(text="🚗 Каталог автомобилей", callback_data="stock_catalog")
    builder.button(text="🔍 Найти по VIN", callback_data="stock_search_vin")
    builder.button(text="📊 Статистика", callback_data="stock_stats")
    builder.button(text="🔄 Обновить данные", callback_data="stock_refresh")
    builder.adjust(1)

    return builder.as_markup()




def get_vehicle_details_keyboard(brand: str, model: str) -> InlineKeyboardMarkup:
    """Клавиатура для просмотра деталей автомобиля"""
    builder = InlineKeyboardBuilder()
    builder.button(text="Написать Задачу", callback_data="to_preparation")
    builder.button(text="Заметки", callback_data="check_notes")
    builder.button(text="Главное Меню", callback_data="back_to_main_menu")
    builder.adjust(1)

    return builder.as_markup()


