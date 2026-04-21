from aiogram import Router, F
from aiogram.enums import ParseMode
from aiogram.types import CallbackQuery

from keyboards.china_kb import start_china, finish_china
from keyboards.preparation_task import menu_preparation_task
from setting import CHINA, AWAIT_PREPARATION
from services.get_datetime import get_datetime

china_router = Router()

@china_router.callback_query(F.data == "go_to_china")
async def _go_to_china(callback: CallbackQuery):
    await callback.message.copy_to(chat_id=CHINA,
                                   reply_markup=await start_china())
    await callback.message.delete()
    await callback.answer("✅ Автомобиль в Малярке! 🇨🇳",
                          show_alert=True)
    await callback.answer()


@china_router.callback_query(F.data == "start_china")
async def _start_china(callback: CallbackQuery):
    await callback.message.edit_reply_markup(reply_markup=await finish_china())
    await callback.answer()

@china_router.callback_query(F.data == "finish_china")
async def _finish_china(callback: CallbackQuery):
    dt = await get_datetime()
    await callback.message.edit_caption(caption=f"{callback.message.caption}\n"
                                                f"{dt}\n"
                                                f"<b>🇨🇳 Автомобиль вернулся с Китая</b>",
                                        parse_mode=ParseMode.HTML)
    await callback.message.copy_to(chat_id=AWAIT_PREPARATION,
                                   reply_markup=await menu_preparation_task())
    await callback.message.delete()
    await callback.answer()