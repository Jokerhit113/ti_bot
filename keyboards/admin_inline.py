# keyboards/admin_inline.py
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from typing import List
from database.models import AdminUser


def get_admin_main_keyboard() -> InlineKeyboardMarkup:
    """Главное меню администратора"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="👥 Пользователи", callback_data="admin:users_list"))
    builder.row(InlineKeyboardButton(text="➕ Добавить пользователя", callback_data="admin:user_add"))
    builder.row(InlineKeyboardButton(text="📊 Статистика", callback_data="admin:stats"))
    builder.row(InlineKeyboardButton(text="📊 Отчёт по работам", callback_data="work_reports"))
    builder.row(InlineKeyboardButton(text="📊 Статистика по складу", callback_data="send_stock_report_now"))


    builder.row(InlineKeyboardButton(text="🔙 В главное меню", callback_data="menu_main"))
    return builder.as_markup()


def get_users_list_keyboard(users: List[AdminUser], page: int = 0, page_size: int = 10) -> InlineKeyboardMarkup:
    """Список пользователей с пагинацией"""
    builder = InlineKeyboardBuilder()
    start = page * page_size
    end = start + page_size
    users_page = users[start:end]

    for user in users_page:
        status = "✅" if user.is_active else "❌"
        admin_mark = "👑" if user.is_main_admin else ""
        text = f"{status} {admin_mark} {user.first_name} {user.last_name or ''}"
        builder.row(
            InlineKeyboardButton(text=text[:50], callback_data=f"admin:user_edit:{user.user_id}")
        )

    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton(text="⬅️", callback_data=f"admin:users_page:{page - 1}"))
    if end < len(users):
        nav_buttons.append(InlineKeyboardButton(text="➡️", callback_data=f"admin:users_page:{page + 1}"))
    if nav_buttons:
        builder.row(*nav_buttons)

    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="admin:menu"),
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu_main")
    )
    return builder.as_markup()


def get_user_edit_keyboard(user: AdminUser) -> InlineKeyboardMarkup:
    """Клавиатура редактирования пользователя — 🔧 ДОБАВЛЕНА ФАМИЛИЯ"""
    builder = InlineKeyboardBuilder()

    status_text = "🔓 Разблокировать" if not user.is_active else "🔒 Заблокировать"
    status_action = "unblock" if not user.is_active else "block"

    # 🔧 Три кнопки редактирования в ряд
    builder.row(
        InlineKeyboardButton(text="✏️ Имя", callback_data=f"admin:user_edit_name:{user.user_id}"),
        InlineKeyboardButton(text="✏️ Фамилия", callback_data=f"admin:user_edit_lastname:{user.user_id}"),
        InlineKeyboardButton(text="✏️ Должность", callback_data=f"admin:user_edit_pos:{user.user_id}")
    )

    builder.row(
        InlineKeyboardButton(text=status_text, callback_data=f"admin:user_{status_action}:{user.user_id}")
    )

    if not user.is_main_admin:
        builder.row(
            InlineKeyboardButton(text="🗑️ Удалить", callback_data=f"admin:user_delete:{user.user_id}")
        )

    builder.row(
        InlineKeyboardButton(text="🔙 К списку", callback_data="admin:users_list"),
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu_main")
    )
    return builder.as_markup()


def get_contact_request_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура с кнопкой отправки контакта"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Отправить контакт", request_contact=True)],
            [KeyboardButton(text="❌ Отмена")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )


def get_position_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура для ввода должности"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Менеджер по продажам"), KeyboardButton(text="Менеджер по приёму")],
            [KeyboardButton(text="Руководитель"), KeyboardButton(text="Техник")],
            [KeyboardButton(text="Пользователь"), KeyboardButton(text="Фотограф")],
            [KeyboardButton(text="❌ Отмена")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )


def get_confirm_keyboard(action: str, user_id: int) -> InlineKeyboardMarkup:
    """Клавиатура подтверждения действия"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"admin:confirm:{action}:{user_id}"),
        InlineKeyboardButton(text="❌ Отмена", callback_data=f"admin:user_edit:{user_id}")
    )
    return builder.as_markup()