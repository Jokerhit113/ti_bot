from aiogram import Router, F
from aiogram.types import CallbackQuery
from keyboards.photozone_kb import start_photozone, finish_photozone
from setting import PHOTO_ZONE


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

# @photozone_router.callback_query(F.data == "finish_photozone")
# async def _finish_photozone(callback: CallbackQuery):
#     dt = await get_datetime()
#     await callback.message.edit_caption(caption=f"{callback.message.caption}\n"
#                                                 f"{dt}\n"
#                                                 f"<b>📸 Автомобиль вернулся Фотозоны</b>",
#                                         parse_mode=ParseMode.HTML)
#     await callback.message.copy_to(chat_id=AWAIT_PREPARATION,
#                                    reply_markup=await menu_preparation_task())
#     await callback.answer("Если есть Доп. работы - пропиши в комментариях", show_alert=True)
#     await callback.answer()

# handlers/photozone.py (обнови _finish_photozone)

# @photozone_router.callback_query(F.data == "finish_photozone")
# async def _finish_photozone(callback: CallbackQuery):
#     """Завершение фотосессии + снятие статуса в MaxPoster"""
#     # 🔧 1. Получаем VIN из состояния или caption
#     caption = callback.message.caption or ""
#     for line in caption.split('\n'):
#         if '🔢 VIN: ' in line:
#             vin = line.split('🔢 VIN:')[1].strip()
#             break
#
#     # 🔧 2. Получаем vehicle_id из БД
#     vehicle_id = None
#     if vin:
#         async with async_session() as session:
#             from database.repositories.vehicle_repo import VehicleRepository
#             repo = VehicleRepository(session)
#             vehicle = await repo.get_vehicle_by_vin(vin)
#             if vehicle:
#                 vehicle_id = vehicle.vehicle_id  # ID из MaxPoster API
#
#
#     # 🔧 3. Снимаем статус в MaxPoster (если есть vehicle_id)
#     if vehicle_id:
#         api = MaxPosterAPI(auth_token=MAXPOSTER_TOKEN)
#         success = await api.remove_vehicle_status(
#             vehicle_id=vehicle_id,
#             status_type="content_preparation",
#             deletion_comment="Фотосессия завершена пользователем через бота"
#         )
#
#         status_text = "✅ Статус снят в MaxPoster" if success else "⚠️ Не удалось снять статус в MaxPoster"
#     else:
#         status_text = "⚠️ vehicle_id не найден в БД"
#
#
#     # 🔧 4. Обновляем интерфейс
#     dt = await get_datetime()
#     await callback.message.edit_caption(
#         caption=f"{callback.message.caption}\n"
#                 f"{dt}\n"
#                 f"📸 Автомобиль вернулся из Фотозоны\n"
#                 f"{status_text}",
#         parse_mode=ParseMode.HTML
#     )
#
#     await callback.message.copy_to(
#         chat_id=AWAIT_PREPARATION,
#         reply_markup=await menu_preparation_task()
#     )
#     await callback.message.delete()
#     await callback.answer("📸 Фотосессия завершена!", show_alert=True)