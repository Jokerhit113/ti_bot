# keyboards/main_menu_inline.py
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from typing import List


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Главное меню бота"""
    builder = InlineKeyboardBuilder()
    builder.button(text="#️⃣ Сверка номера ДВС", callback_data="tusk_engine_number")
    builder.button(text="🚗 Каталог автомобилей", callback_data="stock_catalog")
    builder.button(text="🔍 Найти по VIN", callback_data="stock_search_vin")
    builder.button(text="📊 Статистика", callback_data="stock_stats")
    builder.button(text="🔄 Обновить данные", callback_data="stock_refresh")
    builder.adjust(1)

    return builder.as_markup()




async def get_vehicle_details_keyboard():
    """Клавиатура для просмотра деталей автомобиля"""
    builder = InlineKeyboardBuilder()
    builder.button(text="📝 Написать Задачу", callback_data="to_preparation")
    builder.button(text="🧼 На Мойку", callback_data="go_to_carwash")
    builder.button(text="📄 Заметки", callback_data="check_notes")
    builder.button(text="⚙️ Заметки по ремонту", callback_data="check_notes_repair")
    builder.button(text="📕 Автотека", callback_data="get_autoteka")
    builder.button(text="🖼 Все Фото", callback_data="get_all_photo")
    builder.button(text="🏠 Главное Меню", callback_data="back_to_main_menu")
    builder.adjust(1)

    return builder.as_markup()

async def back_to_main_menu_kb():
    """Клавиатура для просмотра деталей автомобиля"""
    builder = InlineKeyboardBuilder()
    builder.button(text="🏠 Главное Меню", callback_data="back_to_main_menu")
    return builder.as_markup()