# keyboards/inline.py
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from typing import List, Optional


async def get_statistic_kb(
        incontent: int = 0,
        inrepair: int = 0,
        inpresalepreparation: int = 0,
        inreserve: int = 0,
        inlogistics: int = 0,
        inlegal: int = 0,
        inproblems: int = 0
) -> InlineKeyboardMarkup:
    """
    Клавиатура со статистикой по статусам
    """
    builder = InlineKeyboardBuilder()

    builder.button(
        text=f"📸 Подготовка контента ({incontent})",
        callback_data="statistic:1"
    )
    builder.button(
        text=f"🔧 Ремонт ({inrepair})",
        callback_data="statistic:2"
    )
    builder.button(
        text=f"⚙️ Подготовка ({inpresalepreparation})",
        callback_data="statistic:3"
    )
    builder.button(
        text=f"🔒 Резерв ({inreserve})",
        callback_data="statistic:4"
    )
    builder.button(
        text=f"🛤 Логистика ({inlogistics})",
        callback_data="statistic:5"
    )
    builder.button(
        text=f"🚨 Юридические проблемы ({inlegal})",
        callback_data="statistic:6"
    )
    builder.button(
        text=f"🧾 Прочие проблемы ({inproblems})",
        callback_data="statistic:7"
    )
    builder.button(
        text="❌ Скрыть",
        callback_data="delete_message"
    )

    builder.adjust(1, 1, 1, 1, 1, 1, 1, 2)  # По 1 в ряд, последние 2 вместе
    return builder.as_markup()


async def get_vehicles_list_keyboard(
        status_code: str,
        page: int = 0,
        total_pages: int = 1
) -> InlineKeyboardMarkup:
    """
    Клавиатура для навигации по списку автомобилей

    :param status_code: код статуса (1-7)
    :param page: текущая страница
    :param total_pages: всего страниц
    """
    builder = InlineKeyboardBuilder()

    # Навигация по страницам
    nav_buttons = []
    if page > 0:
        nav_buttons.append(
            InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data=f"vehicles_page:{status_code}:{page - 1}"
            )
        )
    if page < total_pages - 1:
        nav_buttons.append(
            InlineKeyboardButton(
                text="Вперёд ➡️",
                callback_data=f"vehicles_page:{status_code}:{page + 1}"
            )
        )

    if nav_buttons:
        builder.row(*nav_buttons)

    # Кнопки управления
    builder.row(
        InlineKeyboardButton(text="🔙 К статистике", callback_data="show_statistics"),
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu_main")
    )

    return builder.as_markup()


async def get_vehicle_detail_keyboard(status_code: str) -> InlineKeyboardMarkup:
    """
    Клавиатура для просмотра деталей автомобиля
    """
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(text="🔙 К списку", callback_data=f"vehicles_list:{status_code}"),
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu_main")
    )

    return builder.as_markup()