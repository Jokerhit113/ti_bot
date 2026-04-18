# keyboards/work_inline.py
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from datetime import datetime


def get_work_categories_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура категорий работ"""
    builder = InlineKeyboardBuilder()

    builder.row(InlineKeyboardButton(text="🧹 Химчистка", callback_data="work_category:cleaning"))
    builder.row(InlineKeyboardButton(text="✨ Полировка", callback_data="work_category:polish"))
    builder.row(InlineKeyboardButton(text="🎨 Покраска", callback_data="work_category:painting"))
    builder.row(InlineKeyboardButton(text="🔧 Тех. обслуживание", callback_data="work_category:maintenance"))
    builder.row(InlineKeyboardButton(text="🛞 Шиномонтаж", callback_data="work_category:tires"))
    builder.row(InlineKeyboardButton(text="🧽 Прочие услуги", callback_data="work_category:other"))
    builder.row(InlineKeyboardButton(text="🔙 Назад", callback_data="menu_back"))

    return builder.as_markup()


def get_work_services_keyboard(category: str, services: list) -> InlineKeyboardMarkup:
    """Клавиатура услуг категории"""
    builder = InlineKeyboardBuilder()

    for name, code in services:
        builder.row(InlineKeyboardButton(text=name, callback_data=code))

    builder.row(InlineKeyboardButton(text="🔙 К категориям", callback_data="start_preparation_work"))

    return builder.as_markup()


def get_work_complete_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура завершения работ"""
    builder = InlineKeyboardBuilder()

    builder.row(InlineKeyboardButton(text="✅ Завершить подготовку", callback_data="preparation_complete"))
    builder.row(InlineKeyboardButton(text="📸 Фотозона завершена", callback_data="finish_photozone"))
    builder.row(InlineKeyboardButton(text="🔙 Назад", callback_data="menu_back"))

    return builder.as_markup()


def get_month_select_keyboard(year: int, month: int) -> InlineKeyboardMarkup:
    """Клавиатура выбора месяца для отчёта"""
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(text="⬅️", callback_data=f"report_month:{year}:{month - 1}"),
        InlineKeyboardButton(text=f"📅 {month:02d}.{year}", callback_data="report_current"),
        InlineKeyboardButton(text="➡️", callback_data=f"report_month:{year}:{month + 1}")
    )

    builder.row(
        InlineKeyboardButton(text="👥 Подготовщики", callback_data="report_preparers"),
        InlineKeyboardButton(text="📸 Фотографы", callback_data="report_photographers")
    )
    # 🔧 Добавляем кнопку скачивания отчёта с year/month
    builder.row(
        InlineKeyboardButton(
            text="📩 Скачать отчёт",
            callback_data=f"get_full_report:{year}:{month}"
        )
    )
    builder.row(InlineKeyboardButton(text="🔙 Назад", callback_data="admin:menu"))

    return builder.as_markup()


def get_engine_check_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура сверки номера двигателя"""
    builder = InlineKeyboardBuilder()

    builder.row(InlineKeyboardButton(text="✅ Соответствует", callback_data="respond"))
    builder.row(InlineKeyboardButton(text="❌ Не соответствует", callback_data="does_not_match"))
    builder.row(InlineKeyboardButton(text="⚠️ Не читаемый", callback_data="unreadable"))

    return builder.as_markup()


def get_preparers_list_keyboard(year: int, month: int, preparers: list) -> InlineKeyboardMarkup:
    """
    Клавиатура со списком подготовщиков для выбора детального отчёта
    """
    builder = InlineKeyboardBuilder()

    for prep in sorted(preparers, key=lambda x: -x['total_price']):
        text = f"👤 {prep['preparer_name']} ({prep['total_works']} работ, {prep['total_price']:,}₽)"
        builder.row(
            InlineKeyboardButton(
                text=text[:50],
                callback_data=f"report_preparer_detail:{prep['preparer_id']}:{year}:{month}"
            )
        )

    builder.row(
        InlineKeyboardButton(text="🔙 Назад к отчётам", callback_data="work_reports")
    )

    return builder.as_markup()


def get_preparer_detail_keyboard(preparer_id: int, year: int, month: int, vin: str = None) -> InlineKeyboardMarkup:
    """
    Клавиатура для детального отчёта подготовщика
    """
    builder = InlineKeyboardBuilder()

    if vin:
        # Если смотрим конкретный VIN — кнопка назад к списку VIN
        builder.row(
            InlineKeyboardButton(
                text="🔙 К списку автомобилей",
                callback_data=f"report_preparer_detail:{preparer_id}:{year}:{month}"
            )
        )
    else:
        # Если смотрим список VIN — кнопка назад к списку подготовщиков
        builder.row(
            InlineKeyboardButton(
                text="🔙 К списку подготовщиков",
                callback_data="report_preparers_list"
            )
        )

    builder.row(
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="admin:menu")
    )

    return builder.as_markup()


# keyboards/work_inline.py (добавь в конец файла)

def get_preparer_vin_detail_keyboard(preparer_id: int, year: int, month: int) -> InlineKeyboardMarkup:
    """
    Клавиатура для просмотра деталей по VIN
    """
    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(
            text="🔙 К списку автомобилей",
            callback_data=f"report_preparer_detail:{preparer_id}:{year}:{month}"
        )
    )
    builder.row(
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="admin:menu")
    )

    return builder.as_markup()