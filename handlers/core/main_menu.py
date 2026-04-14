from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from keyboards.main_menu_inline import get_main_menu_keyboard

main_menu_router = Router()
# ==================== ГЛАВНОЕ МЕНЮ ====================

@main_menu_router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    """Команда /start — главное меню"""
    await state.clear()
    await message.answer(
        "👋 <b>Привет! Я бот для работы с МАХ Poster</b>\n\n"
        "Выберите действие:",
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML"
    )


@main_menu_router.callback_query(F.data == "menu_main")
async def handle_main_menu(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню"""
    await state.clear()
    await callback.message.edit_text(
        "🏠 <b>Главное меню</b>\n\nВыберите действие:",
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()