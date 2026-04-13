# keyboards/inline.py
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


def get_brands_keyboard(brands: List[str], page: int = 0, page_size: int = 20) -> InlineKeyboardMarkup:
    """Клавиатура с марками автомобилей"""
    builder = InlineKeyboardBuilder()

    start = page * page_size
    end = start + page_size
    brands_page = brands[start:end]

    for brand in brands_page:
        builder.row(
            InlineKeyboardButton(
                text=f"🚗 {brand}",
                callback_data=f"brand_select:{brand}"
            )
        )

    # Навигация по страницам
    nav_buttons = []
    if page > 0:
        nav_buttons.append(
            InlineKeyboardButton(text="⬅️ Назад", callback_data=f"brands_page:{page - 1}")
        )
    if end < len(brands):
        nav_buttons.append(
            InlineKeyboardButton(text="Вперёд ➡️", callback_data=f"brands_page:{page + 1}")
        )
    if nav_buttons:
        builder.row(*nav_buttons)

    # Кнопки управления
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="menu_back"),
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu_main")
    )
    builder.adjust(2)

    return builder.as_markup()


def get_models_keyboard(brand: str, models: List[str], page: int = 0, page_size: int = 20) -> InlineKeyboardMarkup:
    """Клавиатура с моделями для выбранной марки"""
    builder = InlineKeyboardBuilder()

    start = page * page_size
    end = start + page_size
    models_page = models[start:end]

    for model in models_page:
        builder.row(
            InlineKeyboardButton(
                text=f"🚙 {model}",
                callback_data=f"model_select:{brand}:{model}"
            )
        )

    # Навигация по страницам
    nav_buttons = []
    if page > 0:
        nav_buttons.append(
            InlineKeyboardButton(text="⬅️ Назад", callback_data=f"models_page:{brand}:{page - 1}")
        )
    if end < len(models):
        nav_buttons.append(
            InlineKeyboardButton(text="Вперёд ➡️", callback_data=f"models_page:{brand}:{page + 1}")
        )
    if nav_buttons:
        builder.row(*nav_buttons)

    # Кнопки управления
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="brands_list"),
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu_main")
    )
    builder.adjust(2)
    return builder.as_markup()


def get_vehicles_keyboard(brand: str, model: str, vehicles: List[dict], page: int = 0,
                          page_size: int = 20) -> InlineKeyboardMarkup:
    """Клавиатура с автомобилями (последние 4 цифры VIN)"""
    builder = InlineKeyboardBuilder()

    start = page * page_size
    end = start + page_size
    vehicles_page = vehicles[start:end]

    for v in vehicles_page:
        vin_last4 = v['vin'][-4:] if v['vin'] and len(v['vin']) >= 4 else "????"
        modification = v['modification'] if v['modification'] else "Не указано"
        year = v['year'] if v['year'] else "Не указано"
        builder.row(
            InlineKeyboardButton(
                text=f"{year} г. | {modification}: {vin_last4}",
                callback_data=f"vehicle_details:{v['id']}"
            )
        )

    # Навигация по страницам
    nav_buttons = []
    if page > 0:
        nav_buttons.append(
            InlineKeyboardButton(text="⬅️ Назад", callback_data=f"vehicles_page:{brand}:{model}:{page - 1}")
        )
    if end < len(vehicles):
        nav_buttons.append(
            InlineKeyboardButton(text="Вперёд ➡️", callback_data=f"vehicles_page:{brand}:{model}:{page + 1}")
        )
    if nav_buttons:
        builder.row(*nav_buttons)

    # Кнопки управления
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data=f"models_list:{brand}"),
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu_main")
    )

    return builder.as_markup()


def get_vehicle_details_keyboard(brand: str, model: str) -> InlineKeyboardMarkup:
    """Клавиатура для просмотра деталей автомобиля"""
    builder = InlineKeyboardBuilder()
    builder.button(text="На подготовку", callback_data="to_preparation")
    builder.button(text="Заметки", callback_data="check_notes")
    builder.button(text="Главное Меню", callback_data="back_to_main_menu")
    builder.adjust(1)

    # builder.row(
    #     InlineKeyboardButton(text="🔙 Назад", callback_data=f"vehicles_list:{brand}:{model}"),
    #     InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu_main")
    # )

    return builder.as_markup()


def get_back_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой назад"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="menu_back"),
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu_main")
    )
    return builder.as_markup()