from aiogram import Router, F
from aiogram.enums import ParseMode
from aiogram.types import CallbackQuery

from keyboards.photozone_kb import start_photozone, finish_photozone
from keyboards.preparation_task import menu_preparation_task
from setting import PHOTO_ZONE, get_datetime, AWAIT_PREPARATION

photozone_router = Router()

@photozone_router.callback_query(F.data == "go_to_photozone")
async def _go_to_photozone(callback: CallbackQuery):
    await callback.message.copy_to(chat_id=PHOTO_ZONE,
                                   reply_markup=await start_photozone())
    await callback.message.delete()
    await callback.answer("✅ Автомобиль Отправлен на Фотозону",
                          show_alert=True)
    await callback.answer()


@photozone_router.callback_query(F.data == "start_photozone")
async def _start_photozone(callback: CallbackQuery):
    await callback.message.edit_reply_markup(reply_markup=await finish_photozone())
    await callback.answer()

@photozone_router.callback_query(F.data == "finish_photozone")
async def _finish_photozone(callback: CallbackQuery):
    dt = await get_datetime()
    await callback.message.edit_caption(caption=f"{callback.message.caption}\n"
                                                f"{dt}\n"
                                                f"<b>📸 Автомобиль вернулся Фотозоны</b>",
                                        parse_mode=ParseMode.HTML)
    await callback.message.copy_to(chat_id=AWAIT_PREPARATION,
                                   reply_markup=await menu_preparation_task())
    await callback.message.delete()
    await callback.answer()