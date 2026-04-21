# keyboards/statistic_kb.py
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


async def get_statistic_kb(
        incontent: int = 0,
        inrepair: int = 0,
        inpresalepreparation: int = 0,
        inreserve: int = 0,
        inlogistics: int = 0,
        inlegal: int = 0,
        inproblems: int = 0
) -> InlineKeyboardMarkup:
    """Клавиатура со статусами для статистики"""
    builder = InlineKeyboardBuilder()

    # Добавляем кнопки только если есть авто в статусе
    if incontent > 0:
        builder.row(InlineKeyboardButton(text=f"📸 Подготовка контента ({incontent})",
                                         callback_data="statistic:content_preparation"))

    if inrepair > 0:
        builder.row(InlineKeyboardButton(text=f"🔧 Ремонт ({inrepair})", callback_data="statistic:repair"))

    if inpresalepreparation > 0:
        builder.row(
            InlineKeyboardButton(text=f"⚙️ Подготовка ({inpresalepreparation})", callback_data="statistic:preparation"))

    if inreserve > 0:
        builder.row(InlineKeyboardButton(text=f"🔒 Резерв ({inreserve})", callback_data="statistic:reserve"))

    if inlogistics > 0:
        builder.row(InlineKeyboardButton(text=f"🛤 Логистика ({inlogistics})", callback_data="statistic:logistics"))

    if inlegal > 0:
        builder.row(InlineKeyboardButton(text=f"🚨 Юридические проблемы ({inlegal})", callback_data="statistic:legal"))

    if inproblems > 0:
        builder.row(InlineKeyboardButton(text=f"🧾 Прочие проблемы ({inproblems})", callback_data="statistic:problems"))

    builder.row(InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main_menu"))

    return builder.as_markup()


async def get_vehicles_list_keyboard(status_key: str, page: int, total_pages: int) -> InlineKeyboardMarkup:
    """Клавиатура пагинации для списка авто"""
    builder = InlineKeyboardBuilder()

    if page > 0:
        builder.button(text="⬅️ Назад", callback_data=f"vehicles_page:{status_key}:{page - 1}")

    if page < total_pages - 1:
        builder.button(text="Вперёд ➡️", callback_data=f"vehicles_page:{status_key}:{page + 1}")

    builder.button(text="🔙 К статусам", callback_data="show_statistics")

    builder.adjust(2)
    return builder.as_markup()


async def get_vehicle_detail_keyboard(status_key: str) -> InlineKeyboardMarkup:
    """Клавиатура для деталей автомобиля"""
    builder = InlineKeyboardBuilder()

    builder.row(InlineKeyboardButton(text="🔙 К списку", callback_data=f"statistic:{status_key}"))
    builder.row(InlineKeyboardButton(text="🏠 Главное меню", callback_data="admin:menu"))

    return builder.as_markup()