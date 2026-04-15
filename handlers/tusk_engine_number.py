from aiogram import Router, F
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from keyboards.check_engine_number import get_keyboard_start_tusk_engine_number, get_keyboard_end_tusk_engine_number, \
    get_keyboard_change_response
from setting import ENGINE_NUMBER, TEST_CHANEL
from states import TuskState

tusk_engine_number_router = Router()

@tusk_engine_number_router.callback_query(F.data == "tusk_engine_number")
async def tusk_engine_number_callback_query(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer(text="<b>Отправь 1 фото ПТС с номером Двигателя!</b>",
                                  parse_mode=ParseMode.HTML)
    await state.set_state(TuskState.engine_number)
    await callback.answer("")

@tusk_engine_number_router.message(TuskState.engine_number)
async def get_photo_engine_number_pts(message: Message, state: FSMContext):
    if not message.photo:
        await message.answer("<b>Отправь ФОТОГРАФИЮ ПТС с номером ДВС!</b>",
                             parse_mode=ParseMode.HTML)
    else:
        await message.copy_to(chat_id=TEST_CHANEL,
                              reply_markup=await get_keyboard_start_tusk_engine_number(),
                              caption=f"Задача по сверке отправил {message.from_user.first_name} @{message.from_user.username}")
        await message.answer("<b>Задача по сверке Отправлена Подготовщикам!</b>",
                             parse_mode=ParseMode.HTML)
        await state.clear()

@tusk_engine_number_router.callback_query(F.data == "start_tusk_engine_number")
async def start_tusk_engine_number(callback: CallbackQuery):
    await callback.message.edit_caption(caption=f"{callback.message.caption}\n\n"
                                             f"{callback.message.from_user.first_name} @{callback.message.from_user.username} Взял задачу в работу.",
                                        reply_markup=await get_keyboard_end_tusk_engine_number())

    await callback.answer()

@tusk_engine_number_router.callback_query(F.data == "end_tusk_engine_number")
async def end_tusk_engine_number(callback: CallbackQuery):
    await callback.message.edit_caption(caption=f"{callback.message.caption}\n\n"
                                             f"{callback.message.from_user.first_name} @{callback.message.from_user.username} Завершил задачу.",
                                        reply_markup=await get_keyboard_change_response())
    await callback.answer()

@tusk_engine_number_router.callback_query(F.data == "respond" or "does_not_match" or "unreadable")
async def response_engine_tusk(callback: CallbackQuery):
    if callback.data == "respond":
        response_tusk = "✅ Номер Двигателя Соответствует"
    elif callback.data == "does_not_match":
       response_tusk = "❌ Номер Двигателя Не Соответствует"
    elif callback.data == "unreadable":
        response_tusk = "⚠️ Номер Двигателя Не Читаемый"
    else:
        response_tusk = "Нет результата"

    await callback.message.edit_caption(caption=f"{callback.message.caption}\n\n"
                                             f"<b>{response_tusk}</b>",
                                        parse_mode=ParseMode.HTML,
                                        reply_markup=None)
    await callback.message.copy_to(chat_id=ENGINE_NUMBER)
    await callback.answer()