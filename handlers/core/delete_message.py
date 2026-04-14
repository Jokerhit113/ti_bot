from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from keyboards.main_menu_inline import get_main_menu_keyboard

delete_message_router = Router()

@delete_message_router.callback_query(F.data == "delete_message")
async  def delete_message(callback: CallbackQuery):
    await callback.message.delete()
    await callback.answer()

@delete_message_router.callback_query(F.data == "back_to_main_menu")
async def back_to_main_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.delete()
    await callback.message.answer(
        "👋 <b>Привет! Я бот для работы с МАХ Poster</b>\n\n"
        "Выберите действие:",
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()