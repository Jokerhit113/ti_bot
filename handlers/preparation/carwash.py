from aiogram import Router, F
from aiogram.enums import ParseMode
from aiogram.types import CallbackQuery

from keyboards.main_menu_inline import get_vehicle_details_keyboard
from keyboards.carwash_kb import menu_carwash_task, start_carwash, finish_carwash
from keyboards.preparation_task import menu_preparation_task
from setting import CAR_WASH, AWAIT_PREPARATION
from services.get_datetime import get_datetime

carwash_router = Router()

@carwash_router.callback_query(F.data.startswith("carwash:"))
async def carwash_data(callback: CallbackQuery):
    name = await get_name_carwash(callback.data.split(":")[1])
    await callback.message.edit_caption(caption=f"{callback.message.caption}\n\n"
                                                f"🔸 Как помыть:\n"
                                        f"{name}",
                                        reply_markup=await menu_carwash_task())
    await callback.answer(f"Добавлено: {name}")

    await callback.answer()


@carwash_router.callback_query(F.data == "carwash_back")
async def back_menu_car(callback: CallbackQuery):
    await callback.message.edit_reply_markup(reply_markup=await get_vehicle_details_keyboard())
    await callback.answer()


@carwash_router.callback_query(F.data == "carwash_push")
async def carwash_push(callback: CallbackQuery):
    await callback.message.copy_to(chat_id=CAR_WASH,
                                   reply_markup=await start_carwash())
    await callback.message.delete()
    await callback.answer("✅ Автомобиль поставлен в очередь на Мойку!",
                          show_alert=True)
    await callback.answer()


@carwash_router.callback_query(F.data == "start_carwash")
async def carwash_start(callback: CallbackQuery):
    await callback.message.edit_reply_markup(reply_markup=await finish_carwash())
    await callback.answer()

@carwash_router.callback_query(F.data == "finish_carwash")
async def carwash_finish(callback: CallbackQuery):
    dt = await get_datetime()
    await callback.message.edit_caption(caption=f"{callback.message.caption}\n"
                                                f"{dt}\n"
                                                f"💦 <b>Автомобиль вернулся с мойки</b>",
                                        parse_mode=ParseMode.HTML)
    await callback.message.copy_to(chat_id=AWAIT_PREPARATION,
                                   reply_markup=await menu_preparation_task())
    await callback.message.delete()
    await callback.answer()


async def get_name_carwash(name: str) -> str:
    services_map = {
        # 🧹 Химчистка
        "express": "💦 Экспресс",
        "washing": "💧 Перемыв",
        "complex": "🧽 Полностью с ДВС",
        "complex_not_dvs": "🧼Полностью Без ДВС",
    }

    return services_map.get(name, f"❓ Неизвестная услуга ({name})")