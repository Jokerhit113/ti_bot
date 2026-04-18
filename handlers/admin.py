# handlers/admin.py
import logging
from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Contact, ReplyKeyboardRemove
from sqlalchemy import select, func
from database.session import async_session
from database.models import AdminUser
from database.repositories.admin_repo import AdminRepository
from keyboards.admin_inline import (
    get_admin_main_keyboard,
    get_users_list_keyboard,
    get_user_edit_keyboard,
    get_contact_request_keyboard,
    get_position_keyboard,
    get_confirm_keyboard
)
from keyboards.main_menu_inline import get_main_menu_keyboard
from setting import MAIN_ADMIN_ID
from states import AdminState

logger = logging.getLogger(__name__)
admin_router = Router()


# ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================
# handlers/admin.py — в начало файла, после импортов

def extract_user_id_from_callback(callback_data: str) -> int:
    """
    Извлекает user_id из callback_data
    Формат: "admin:action:user_id" или "admin:action:field:user_id"
    """
    parts = callback_data.split(":")
    # Ищем последний элемент, который является числом
    for part in reversed(parts):
        if part.isdigit():
            return int(part)
    raise ValueError(f"Не удалось извлечь user_id из: {callback_data}")


async def check_main_admin(user_id: int) -> bool:
    """Проверка прав главного администратора"""
    async with async_session() as session:
        repo = AdminRepository(session)
        return await repo.is_main_admin(user_id) or user_id == MAIN_ADMIN_ID


async def check_user_access(user_id: int) -> bool:
    """Проверка доступа пользователя к боту"""
    async with async_session() as session:
        repo = AdminRepository(session)
        return await repo.is_admin(user_id) or user_id == MAIN_ADMIN_ID


def extract_user_id_from_callback(callback_data: str) -> int:
    """
    Извлекает user_id из callback_data
    Формат: "admin:action:user_id" или "admin:action:field:user_id"
    """
    parts = callback_data.split(":")
    # Ищем последний элемент, который является числом
    for part in reversed(parts):
        if part.isdigit():
            return int(part)
    raise ValueError(f"Не удалось извлечь user_id из: {callback_data}")


# ==================== ГЛАВНОЕ МЕНЮ АДМИНА ====================

@admin_router.message(Command("admin_menu"))
async def cmd_admin_menu(message: types.Message, state: FSMContext):
    """Команда /admin_menu — вход в панель администратора"""
    if not await check_main_admin(message.from_user.id):
        await message.answer(
            "❌ <b>Доступ запрещён</b>\n\nУ вас нет прав администратора.",
            parse_mode="HTML"
        )
        return

    await state.clear()
    await message.answer(
        "🔐 <b>Панель администратора</b>\n\nУправление доступом пользователей к боту:",
        reply_markup=get_admin_main_keyboard(),
        parse_mode="HTML"
    )


@admin_router.callback_query(F.data == "admin:menu")
async def handle_admin_menu(callback: types.CallbackQuery, state: FSMContext):
    """Возврат в меню администратора"""
    if not await check_main_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return

    await state.clear()
    await callback.message.edit_text(
        "🔐 <b>Панель администратора</b>\n\nУправление доступом пользователей к боту:",
        reply_markup=get_admin_main_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


# ==================== СПИСОК ПОЛЬЗОВАТЕЛЕЙ ====================

@admin_router.callback_query(F.data == "admin:users_list")
async def handle_users_list(callback: types.CallbackQuery):
    """Показать список пользователей"""
    if not await check_main_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return

    await callback.answer()

    async with async_session() as session:
        repo = AdminRepository(session)
        users = await repo.get_all_users()

    if not users:
        await callback.message.edit_text(
            "👥 <b>Пользователи</b>\n\nСписок пуст. Добавьте первого пользователя!",
            reply_markup=get_admin_main_keyboard(),
            parse_mode="HTML"
        )
        return

    await callback.message.edit_text(
        "👥 <b>Пользователи бота</b>\n\nНажмите на пользователя для редактирования:",
        reply_markup=get_users_list_keyboard(users, page=0),
        parse_mode="HTML"
    )


@admin_router.callback_query(F.data.startswith("admin:users_page:"))
async def handle_users_page(callback: types.CallbackQuery):
    """Пагинация списка пользователей"""
    if not await check_main_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return

    page = int(callback.data.split(":")[2])
    await callback.answer()

    async with async_session() as session:
        repo = AdminRepository(session)
        users = await repo.get_all_users()

    await callback.message.edit_text(
        "👥 <b>Пользователи бота</b>\n\nНажмите на пользователя для редактирования:",
        reply_markup=get_users_list_keyboard(users, page=page),
        parse_mode="HTML"
    )


# ==================== РЕДАКТИРОВАНИЕ ПОЛЬЗОВАТЕЛЯ ====================

@admin_router.callback_query(F.data.startswith("admin:user_edit:"))
async def handle_user_edit(callback: types.CallbackQuery):
    if not await check_main_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return

    # 🔧 ИСПРАВЛЕНО:
    user_id = extract_user_id_from_callback(callback.data)

    await callback.answer()

    async with async_session() as session:
        repo = AdminRepository(session)
        user = await repo.get_user_by_id(user_id)

    if not user:
        await callback.message.edit_text(
            "❌ <b>Пользователь не найден</b>",
            reply_markup=get_admin_main_keyboard(),
            parse_mode="HTML"
        )
        return

    status = "✅ Активен" if user.is_active else "❌ Заблокирован"
    admin_mark = "👑 Главный админ" if user.is_main_admin else ""

    text = (
        f"👤 <b>{user.first_name} {user.last_name or ''}</b>\n\n"
        f"🔢 ID: <code>{user.user_id}</code>\n"
        f"📛 @username: @{user.username or 'Не указан'}\n"
        f"💼 Должность: {user.position}\n"
        f"🔐 Статус: {status}\n"
        f"{admin_mark}"
    )

    await callback.message.edit_text(
        text,
        reply_markup=get_user_edit_keyboard(user),
        parse_mode="HTML"
    )


# 🔧 ИСПРАВЛЕНО: Редактирование имени
@admin_router.callback_query(F.data.startswith("admin:user_edit_name:"))
async def handle_edit_name(callback: types.CallbackQuery, state: FSMContext):
    if not await check_main_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return

    # 🔧 ИСПРАВЛЕНО:
    user_id = extract_user_id_from_callback(callback.data)

    await state.update_data(edit_user_id=user_id, edit_field="first_name")
    await state.set_state(AdminState.edit_field)

    await callback.message.delete()
    await callback.message.answer(
        "✏️ <b>Изменение имени</b>\n\nВведите новое имя:",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode="HTML"
    )
    await callback.answer()


# 🔧 НОВОЕ: Редактирование фамилии
@admin_router.callback_query(F.data.startswith("admin:user_edit_lastname:"))
async def handle_edit_lastname(callback: types.CallbackQuery, state: FSMContext):
    """Начать редактирование фамилии"""
    if not await check_main_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return

    user_id = extract_user_id_from_callback(callback.data)
    await state.update_data(edit_user_id=user_id, edit_field="last_name")
    await state.set_state(AdminState.edit_field)

    await callback.message.delete()
    await callback.message.answer(
        "✏️ <b>Изменение фамилии</b>\n\nВведите новую фамилию пользователя:",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode="HTML"
    )
    await callback.answer()


# 🔧 ИСПРАВЛЕНО: Редактирование должности
@admin_router.callback_query(F.data.startswith("admin:user_edit_pos:"))
async def handle_edit_position(callback: types.CallbackQuery, state: FSMContext):
    if not await check_main_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return

    # 🔧 ИСПРАВЛЕНО:
    user_id = extract_user_id_from_callback(callback.data)

    await state.update_data(edit_user_id=user_id, edit_field="position")
    await state.set_state(AdminState.edit_field)

    await callback.message.delete()
    await callback.message.answer(
        "✏️ <b>Изменение должности</b>\n\nВведите новую должность:",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode="HTML"
    )
    await callback.answer()

# 🔧 ИСПРАВЛЕНО: Блокировка/разблокировка
@admin_router.callback_query(F.data.startswith("admin:user_block:"))
@admin_router.callback_query(F.data.startswith("admin:user_unblock:"))
async def handle_toggle_active(callback: types.CallbackQuery):
    """Блокировка/разблокировка пользователя"""
    if not await check_main_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return

    # 🔧 ИСПРАВЛЕНО: Правильное извлечение user_id
    action = "block" if "block:" in callback.data else "unblock"
    user_id = extract_user_id_from_callback(callback.data)  # ✅ Вместо get_user_id()

    async with async_session() as session:
        repo = AdminRepository(session)
        user = await repo.get_user_by_id(user_id)

    # 🔧 ИСПРАВЛЕНО: Раздельная проверка
    if not user:
        await callback.answer("⚠️ Пользователь не найден", show_alert=True)
        return

    if user.is_main_admin:
        await callback.answer("⚠️ Нельзя изменить главного админа", show_alert=True)
        return

    action_text = "заблокировать" if action == "block" else "разблокировать"

    await callback.message.edit_text(
        f"🔐 <b>Подтверждение</b>\n\n"
        f"Вы действительно хотите {action_text} пользователя?\n\n"
        f"👤 {user.first_name} @{user.username}",
        reply_markup=get_confirm_keyboard(action, user_id),
        parse_mode="HTML"
    )
    await callback.answer()

# 🔧 ИСПРАВЛЕНО: Удаление пользователя
@admin_router.callback_query(F.data.startswith("admin:user_delete:"))
async def handle_delete_user(callback: types.CallbackQuery):
    if not await check_main_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return

    # 🔧 ИСПРАВЛЕНО:
    user_id = extract_user_id_from_callback(callback.data)

    async with async_session() as session:
        repo = AdminRepository(session)
        user = await repo.get_user_by_id(user_id)

    if not user:
        await callback.answer("⚠️ Пользователь не найден", show_alert=True)
        return

    if user.is_main_admin:
        await callback.answer("⚠️ Нельзя удалить главного админа", show_alert=True)
        return

    await callback.message.edit_text(
        f"🗑️ <b>Подтверждение удаления</b>\n\n"
        f"Вы действительно хотите удалить пользователя?\n\n"
        f"👤 {user.first_name} @{user.username}\n"
        f"💼 {user.position}",
        reply_markup=get_confirm_keyboard("delete", user_id),
        parse_mode="HTML"
    )
    await callback.answer()


@admin_router.callback_query(F.data.startswith("admin:confirm:"))
async def handle_confirm_action(callback: types.CallbackQuery):
    """Подтверждение действия"""
    if not await check_main_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return

    parts = callback.data.split(":")
    action = parts[2]
    user_id = int(parts[3])

    async with async_session() as session:
        repo = AdminRepository(session)

        if action == "block":
            await repo.update_user(user_id, is_active=False)
            await callback.answer("🔒 Пользователь заблокирован", show_alert=True)
        elif action == "unblock":
            await repo.update_user(user_id, is_active=True)
            await callback.answer("🔓 Пользователь разблокирован", show_alert=True)
        elif action == "delete":
            await repo.delete_user(user_id)
            await callback.answer("🗑️ Пользователь удалён", show_alert=True)

        await session.commit()
        await session.close()  # 🔧 ДОБАВЛЕНО: явное закрытие сессии

    # Обновляем список
    async with async_session() as session:
        repo = AdminRepository(session)
        users = await repo.get_all_users()
        await session.close()  # 🔧 ДОБАВЛЕНО

    await callback.message.edit_text(
        "👥 <b>Пользователи бота</b>\n\nНажмите на пользователя для редактирования:",
        reply_markup=get_users_list_keyboard(users, page=0),
        parse_mode="HTML"
    )


# ==================== ДОБАВЛЕНИЕ ЧЕРЕЗ КОНТАКТ ====================

@admin_router.callback_query(F.data == "admin:user_add")
async def handle_add_user_start(callback: types.CallbackQuery, state: FSMContext):
    """Начать добавление пользователя через контакт"""
    if not await check_main_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return

    await state.set_state(AdminState.waiting_contact)

    await callback.message.delete()
    await callback.message.answer(
        "➕ <b>Добавление пользователя</b>\n\n"
        "Пожалуйста, отправьте контакт пользователя:\n\n"
        "1. Нажмите кнопку ниже\n2. Выберите контакт из Telegram\n3. Отправьте его боту",
        reply_markup=get_contact_request_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@admin_router.message(AdminState.waiting_contact, F.contact)
async def handle_contact_received(message: types.Message, state: FSMContext):
    """Обработка полученного контакта"""
    contact: Contact = message.contact

    user_id = contact.user_id
    first_name = contact.first_name
    last_name = contact.last_name or ""
    username = contact.first_name

    async with async_session() as session:
        repo = AdminRepository(session)
        existing = await repo.get_user_by_id(user_id)

    if existing:
        await message.answer(
            f"⚠️ <b>Пользователь уже есть в базе</b>\n\n"
            f"👤 {existing.first_name} {existing.last_name or ''}\n"
            f"📛 @{existing.username}\n"
            f"💼 {existing.position}\n"
            f"🔢 ID: <code>{existing.user_id}</code>\n\nВыберите действие:",
            reply_markup=get_admin_main_keyboard(),
            parse_mode="HTML"
        )
        await state.clear()
        return

    await state.update_data(
        contact_user_id=user_id,
        contact_first_name=first_name,
        contact_last_name=last_name,
        contact_username=username
    )

    await message.answer(
        f"✅ <b>Контакт получен</b>\n\n"
        f"👤 Имя: {first_name}\n"
        f"👤 Фамилия: {last_name or 'Не указана'}\n"
        f"📛 Username: @{username if username else 'Не указан'}\n"
        f"🔢 ID: <code>{user_id}</code>\n\n"
        f"Теперь выберите <b>должность</b>:",
        reply_markup=get_position_keyboard(),
        parse_mode="HTML"
    )

    await state.set_state(AdminState.waiting_position)


@admin_router.message(AdminState.waiting_contact, F.text == "❌ Отмена")
@admin_router.message(AdminState.waiting_position, F.text == "❌ Отмена")
async def handle_cancel_add_user(message: types.Message, state: FSMContext):
    """Отмена добавления пользователя"""
    await state.clear()
    await message.answer(
        "❌ <b>Добавление отменено</b>",
        reply_markup=get_admin_main_keyboard(),
        parse_mode="HTML"
    )


@admin_router.message(AdminState.waiting_position)
async def handle_position_received(message: types.Message, state: FSMContext):
    """Обработка выбора должности и создание пользователя"""
    position = message.text.strip()

    data = await state.get_data()
    user_id = data.get("contact_user_id")
    first_name = data.get("contact_first_name")
    last_name = data.get("contact_last_name", "")
    username = data.get("contact_username", "")

    async with async_session() as session:
        repo = AdminRepository(session)

        existing = await repo.get_user_by_id(user_id)
        if existing:
            await message.answer(
                f"⚠️ <b>Пользователь уже существует</b>",
                reply_markup=get_admin_main_keyboard(),
                parse_mode="HTML"
            )
            await state.clear()
            return

        await repo.create_user(
            user_id=user_id,
            username=username,
            first_name=first_name,
            last_name=last_name if last_name else None,
            position=position,
            is_main_admin=False
        )
        await session.commit()

    try:
        await message.bot.send_message(
            chat_id=user_id,
            text=(
                f"👋 <b>Добро пожаловать!</b>\n\n"
                f"Вы добавлены в бот.\n\n"
                f"👤 Имя: {first_name}\n"
                f"💼 Должность: {position}\n\n"
                f"Теперь вы можете пользоваться ботом.\n"
                f"Напишите /start для начала работы."
            ),
            parse_mode="HTML"
        )
    except Exception as e:
        logger.warning(f"Не удалось отправить приветствие пользователю {user_id}: {e}")

    await state.clear()

    await message.answer(
        f"✅ <b>Пользователь успешно добавлен!</b>\n\n"
        f"👤 {first_name} {last_name}\n"
        f"📛 @{username if username else 'Не указан'}\n"
        f"💼 {position}\n"
        f"🔢 ID: <code>{user_id}</code>\n\n"
        f"Пользователю отправлено уведомление.",
        reply_markup=get_admin_main_keyboard(),
        parse_mode="HTML"
    )


@admin_router.message(AdminState.waiting_contact)
async def handle_invalid_contact(message: types.Message):
    """Обработка некорректного ввода (не контакт)"""
    await message.answer(
        "⚠️ Пожалуйста, отправьте контакт",
        reply_markup=get_contact_request_keyboard(),
        parse_mode="HTML"
    )


# 🔧 ИСПРАВЛЕНО: Обработка редактирования поля
@admin_router.message(AdminState.edit_field)
async def handle_edit_field_value(message: types.Message, state: FSMContext):
    """Обработка нового значения поля"""
    data = await state.get_data()
    user_id = data.get("edit_user_id")
    field = data.get("edit_field")
    new_value = message.text.strip()

    if not new_value:
        await message.answer(
            "❌ <b>Значение не может быть пустым</b>\n\nПопробуйте ещё раз:",
            reply_markup=ReplyKeyboardRemove(),
            parse_mode="HTML"
        )
        return

    async with async_session() as session:
        repo = AdminRepository(session)

        if field == "first_name":
            await repo.update_user(user_id, first_name=new_value)
            field_name = "Имя"
        elif field == "last_name":
            await repo.update_user(user_id, last_name=new_value)
            field_name = "Фамилия"
        elif field == "position":
            await repo.update_user(user_id, position=new_value)
            field_name = "Должность"
        else:
            await message.answer("❌ Ошибка: неизвестное поле")
            await state.clear()
            return

        await session.commit()
        await session.close()  # 🔧 ДОБАВЛЕНО

    await state.clear()

    await message.answer(
        f"✅ <b>{field_name} обновлено</b>\n\nНовое значение: {new_value}",
        reply_markup=get_admin_main_keyboard(),
        parse_mode="HTML"
    )

# ==================== СТАТИСТИКА ====================

@admin_router.callback_query(F.data == "admin:stats")
async def handle_admin_stats(callback: types.CallbackQuery):
    """Статистика пользователей"""
    if not await check_main_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещён", show_alert=True)
        return

    await callback.answer()

    async with async_session() as session:
        stmt = select(
            func.count(AdminUser.id).label('total'),
            func.count(AdminUser.id).filter(AdminUser.is_active == True).label('active'),
            func.count(AdminUser.id).filter(AdminUser.is_main_admin == True).label('admins')
        )
        result = await session.execute(stmt)
        stats = result.one()

    text = (
        f"📊 <b>Статистика пользователей</b>\n\n"
        f"👥 <b>Всего:</b> {stats.total}\n"
        f"✅ <b>Активных:</b> {stats.active}\n"
        f"👑 <b>Администраторов:</b> {stats.admins}\n"
        f"❌ <b>Заблокированных:</b> {stats.total - stats.active}\n"
    )

    await callback.message.edit_text(
        text,
        reply_markup=get_admin_main_keyboard(),
        parse_mode="HTML"
    )


# ==================== АВТОРЕГИСТРАЦИЯ ЧЕРЕЗ /START ====================

@admin_router.message(Command("start"))
async def cmd_start(message: types.Message):
    """Обработка /start — автоматическая регистрация"""
    user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    last_name = message.from_user.last_name

    async with async_session() as session:
        repo = AdminRepository(session)
        existing = await repo.get_user_by_id(user_id)

        if existing:
            if existing.is_active:
                await message.answer(
                    f"👋 <b>С возвращением, {first_name}!</b>\n\n"
                    f"Ваша должность: {existing.position}\n"
                    f"Статус: {'✅ Активен' if existing.is_active else '❌ Заблокирован'}",
                    parse_mode="HTML",
                    reply_markup=get_main_menu_keyboard()
                )
            else:
                await message.answer(
                    "❌ <b>Ваш доступ заблокирован</b>\n\nОбратитесь к администратору.",
                    parse_mode="HTML"
                )
            return

        await repo.create_user(
            user_id=user_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
            position="Сотрудник",
        )
        await session.commit()

    await message.answer(
        f"👋 <b>Добро пожаловать, {first_name}!</b>\n\n"
        f"Вы зарегистрированы в системе.\n"
        f"Ваша должность: Сотрудник",
        parse_mode="HTML"
    )