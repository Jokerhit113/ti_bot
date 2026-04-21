# handlers/tusk_engine_number.py
from aiogram import Router, F
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from handlers.core.get_info_user_to_db import get_info_user_to_db
from keyboards.check_engine_number import (
    get_keyboard_start_tusk_engine_number,
    get_keyboard_end_tusk_engine_number,
    get_keyboard_change_response
)
from keyboards.main_menu_inline import back_to_main_menu_kb
from setting import ENGINE_NUMBER, DEJAVU
from states import TuskState
from database.session import async_session
from database.repositories.work_repo import WorkRepository

tusk_engine_number_router = Router()


@tusk_engine_number_router.callback_query(F.data == "tusk_engine_number")
async def tusk_engine_number_callback_query(callback: CallbackQuery, state: FSMContext):
    """Начало сверки номера двигателя"""
    await callback.message.answer(
        text="Отправь 1 фото ПТС с номером Двигателя!",
        parse_mode=ParseMode.HTML
    )
    await state.set_state(TuskState.engine_number)
    await callback.answer()


@tusk_engine_number_router.message(TuskState.engine_number)
async def get_photo_engine_number_pts(message: Message, state: FSMContext):
    """Получение фото ПТС"""
    if not message.photo:
        await message.answer(
            "Отправь ФОТОГРАФИЮ ПТС с номером ДВС!",
            parse_mode=ParseMode.HTML
        )
        return

    # Сохраняем ID сообщения для последующего редактирования
    await state.update_data(engine_message_id=message.message_id)

    # Копируем в канал с клавиатурой
    user = await get_info_user_to_db(message.from_user.id)
    await message.copy_to(
        chat_id=ENGINE_NUMBER,
        reply_markup=await get_keyboard_start_tusk_engine_number(),
        caption=f"Задача по сверке отправил <b>{user.last_name} {user.first_name}</b>",
        parse_mode=ParseMode.HTML
    )

    await message.answer(
        "Задача по сверке Отправлена Подготовщикам!",
        parse_mode=ParseMode.HTML,
        reply_markup=await back_to_main_menu_kb()
    )
    await state.clear()


@tusk_engine_number_router.callback_query(F.data == "start_tusk_engine_number")
async def start_tusk_engine_number(callback: CallbackQuery):
    """Подготовщик взял задачу в работу"""
    user_id = callback.from_user.id
    existing = await get_info_user_to_db(user_id)
    if existing:
        if existing.position in ["Техник", "Главный техник", "Главный Администратор"]:
            await callback.message.edit_caption(
                caption=f"{callback.message.caption}\n\n"
                        f"{existing.last_name} {existing.first_name} Взял задачу в работу.",
                reply_markup=await get_keyboard_end_tusk_engine_number()
            )
            await callback.answer()
        else:
            await callback.answer("Сверку может делать только ТЕХНИК", show_alert=True)
    else:
        await callback.answer("Нет Доступа к сверке", show_alert=True)


@tusk_engine_number_router.callback_query(F.data == "end_tusk_engine_number")
async def end_tusk_engine_number(callback: CallbackQuery):
    """Подготовщик завершил сверку"""
    user_id = callback.from_user.id
    existing = await get_info_user_to_db(user_id)
    if existing:
        if existing.position in ["Техник", "Главный техник", "Главный Администратор"]:
            await callback.message.edit_caption(
                caption=f"{callback.message.caption}\n\n"
                        f"{existing.last_name} {existing.first_name} Завершил задачу.",
                reply_markup=await get_keyboard_change_response()
            )
            await callback.answer()
        else:
            await callback.answer("Сверку может делать только ТЕХНИК", show_alert=True)
    else:
        await callback.answer("Нет Доступа к сверке", show_alert=True)

@tusk_engine_number_router.callback_query(F.data.in_(["respond", "does_not_match", "unreadable"]))
async def response_engine_tusk(callback: CallbackQuery, state: FSMContext):
    """
    ✅ Результат сверки — ЗАПИСЬ В БД БЕЗ VIN
    """
    user_id = callback.from_user.id
    existing = await get_info_user_to_db(user_id)
    if existing:
        if existing.position in ["Техник", "Главный техник", "Главный Администратор"]:
            # Определяем результат
            if callback.data == "respond":
                response_tusk = "✅ Номер Двигателя Соответствует"
                result_code = "match"
            elif callback.data == "does_not_match":
                response_tusk = "❌ Номер Двигателя Не Соответствует"
                result_code = "not_match"
            elif callback.data == "unreadable":
                response_tusk = "⚠️ Номер Двигателя Не Читаемый"
                result_code = "unreadable"
            else:
                response_tusk = "Нет результата"
                result_code = "unreadable"

            # ✅ Запись в БД (БЕЗ VIN!)
            async with async_session() as session:
                repo = WorkRepository(session)
                await repo.add_engine_check(
                    vin=None,  # ✅ VIN не требуется
                    vehicle_id=None,
                    checker_id=callback.from_user.id,
                    checker_name=f"{existing.last_name} {existing.first_name}",
                    result=result_code
                )
                await session.commit()

    # Редактируем сообщение с результатом

            await callback.message.edit_caption(
                caption=f"{callback.message.caption}\n\n"
                        f"{existing.last_name} {existing.first_name} Произвёл сверку:\n"
                        f"<b>{response_tusk}</b>",
                parse_mode=ParseMode.HTML,
                reply_markup=None
            )
        else:
            await callback.answer("Сверку может делать только ТЕХНИК", show_alert=True)
    else:
        await callback.answer("Нет Доступа к сверке", show_alert=True)

    # Копируем в канал сверок
    await callback.message.copy_to(chat_id=DEJAVU)

    await callback.answer()