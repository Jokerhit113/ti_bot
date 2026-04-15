from aiogram import Router, F
from aiogram.enums import ParseMode
from aiogram.types import CallbackQuery

from keyboards.preparation_task import start_preparation_task
from keyboards.carwash_kb import menu_carwash_task
from setting import PREPARATION, TEST_CHANEL

await_preparation_router = Router()

@await_preparation_router.callback_query(F.data == "go_to_preparation")
async def go_to_preparation(callback: CallbackQuery):
    await callback.message.copy_to(chat_id=TEST_CHANEL,
                                   reply_markup=await start_preparation_task(),
                                   parse_mode=ParseMode.HTML)
    await callback.message.delete()
    await callback.answer()

@await_preparation_router.callback_query(F.data == "go_to_carwash")
async def go_to_carwash(callback: CallbackQuery):
    await callback.message.edit_reply_markup(reply_markup=await menu_carwash_task())
    await callback.answer()

