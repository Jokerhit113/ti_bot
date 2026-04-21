import logging
from datetime import datetime
from typing import Dict

from aiogram import Router, F
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery
from database.repositories.vehicle_repo import VehicleRepository
from database.repositories.work_repo import WorkRepository
from database.session import async_session
from handlers.core.get_info_user_to_db import get_info_user_to_db
from keyboards.photozone_kb import start_photozone
from keyboards.preparation_task import menu_preparation_task
from keyboards.work_inline import get_photographer_services_keyboard
from setting import PHOTO_ZONE, AWAIT_PREPARATION
from services.get_datetime import get_datetime
from services.maxposter_api import MaxPosterAPI
from setting import MAXPOSTER_TOKEN


photozone_router = Router()
logger = logging.getLogger(__name__)

PHOTOGRAPHER_SERVICES: Dict[str, str] = {
    "wheels_blackening": "Чернение колёс",
    "stickers_remove": "Удаление наклеек",
    "tape_remove": "Удаление скотча",
    "covers": "Снятие/Установка чехлов",
    "vacuum": "Пылесос салона",
    "paint_disks": "Покраска дисков",
    "plastic_polish": "Полировка пластика",
    "finish_photozone": "Фото Trade-In",
}

# Дефолтные цены для инициализации БД
PHOTOGRAPHER_DEFAULT_PRICES: Dict[str, int] = {
    "wheels_blackening": 0,
    "stickers_remove": 0,
    "tape_remove": 0,
    "covers": 0,
    "vacuum": 0,
    "paint_disks": 0,
    "plastic_polish": 0,
    "finish_photozone": 0,
}


# ==================== ФОТОГРАФ: ВЫБОР УСЛУГ ====================
@photozone_router.callback_query(F.data == "go_to_photozone")
async def _go_to_photozone(callback: CallbackQuery):
    await callback.message.copy_to(chat_id=PHOTO_ZONE,
                                   reply_markup=await start_photozone())
    await callback.message.delete()
    await callback.answer("✅ Автомобиль Отправлен на Фотозону",
                          show_alert=True)


@photozone_router.callback_query(F.data == "start_photozone")
async def _start_photozone(callback: CallbackQuery, state: FSMContext):
    # Извлекаем VIN из caption
    text_caption = callback.message.caption or ""
    vin = None
    for line in text_caption.split('\n'):
        if '🔢 VIN:' in line:
            vin = line.split('🔢 VIN:')[1].strip()
            break

    await state.update_data(current_vin=vin)

    # Получаем vehicle_id из БД
    vehicle_id = None
    if vin:
        async with async_session() as session:
            repo = VehicleRepository(session)
            vehicle = await repo.get_vehicle_by_vin(vin)
            if vehicle:
                vehicle_id = vehicle.vehicle_id

    await state.update_data(current_vehicle_id=vehicle_id)
    await callback.message.edit_reply_markup(reply_markup=get_photographer_services_keyboard())
    await callback.answer()


@photozone_router.callback_query(F.data == "finish_photozone")
async def handle_finish_photozone(callback: CallbackQuery):
    """Завершение фотозоны — запись работы фотографа + снятие статуса в MaxPoster"""

    # 🔧 1. Извлекаем VIN из caption
    text_caption = callback.message.caption or ""
    vin = None
    for line in text_caption.split('\n'):
        if '🔢 VIN:' in line:
            vin = line.split('🔢 VIN:')[1].strip()
            break

    # 🔧 2. Проверяем VIN СРАЗУ (до любых операций)
    if not vin:
        await callback.answer("⚠️ VIN не определён", show_alert=True)
        return

    # 🔧 3. Получаем vehicle_id из БД
    vehicle_id = None
    async with async_session() as session:
        from database.repositories.vehicle_repo import VehicleRepository
        repo = VehicleRepository(session)
        vehicle = await repo.get_vehicle_by_vin(vin)
        if vehicle:
            vehicle_id = vehicle.vehicle_id  # ID из MaxPoster API

    # 🔧 4. Снимаем статус в MaxPoster (если есть vehicle_id)
    status_text = ""
    if vehicle_id:
        api = MaxPosterAPI(auth_token=MAXPOSTER_TOKEN)
        try:
            success = await api.remove_vehicle_status(
                vehicle_id=vehicle_id,
                status_type="content_preparation",
                deletion_comment="Фотосессия завершена пользователем через бота"
            )
            status_text = "✅ Статус снят в MaxPoster\n" if success else "⚠️ Не удалось снять статус в MaxPoster\n"
        finally:
            await api.close()  # 🔧 Закрываем сессию API
    else:
        status_text = "⚠️ vehicle_id не найден в БД\n"
    user = await get_info_user_to_db(callback.from_user.id)
    # 🔧 5. Записываем работу фотографа в БД
    photographer_id = callback.from_user.id
    photographer_name = f"{user.last_name} {user.first_name}"
    now = datetime.now()
    year = now.year
    month = now.month
    # Получаем название и стоимость
    service_code = callback.data

    async with async_session() as session:
        try:
            repo = WorkRepository(session)
            full_code = f"photo_service:{service_code}"

            # 🔧 Получаем стоимость из таблицы work_costs_photographer
            work_cost = await repo.get_photographer_work_cost(full_code)

            if work_cost:
                service_name = work_cost.service_name
                price = work_cost.price
            else:
                # Фолбэк на словарь если запись не найдена
                service_name = PHOTOGRAPHER_SERVICES.get(service_code, "Неизвестно")
                price = PHOTOGRAPHER_DEFAULT_PRICES.get(service_code, 0)

            await repo.add_photographer_work(
                photographer_id=photographer_id,
                photographer_name=photographer_name,
                vin=vin,
                vehicle_id=vehicle_id,
                service_code=f"photo_service:{service_code}",
                service_name=service_name,
                price=price,
                year=year,
                month=month
            )
            await session.commit()
        except Exception as e:
            logger.error(f"❌ Ошибка записи работы фотографа: {e}")
            await session.rollback()

    # 🔧 6. Обновляем интерфейс
    try:
        dt = await get_datetime()
        await callback.message.edit_caption(
            caption=f"{callback.message.caption}\n"
                    f"{dt}\n"
                    f"📸 Автомобиль вернулся из Фотозоны\n"
                    f"{status_text}",
            parse_mode=ParseMode.HTML
        )

        await callback.message.copy_to(
            chat_id=AWAIT_PREPARATION,  # или TEST_CHANEL — проверь константу
            reply_markup=await menu_preparation_task()
        )
        await callback.message.delete()

    except Exception as e:
        logger.error(f"❌ Ошибка обновления интерфейса: {e}")

    await callback.answer("📸 Фотосессия завершена!", show_alert=True)


@photozone_router.callback_query(F.data.startswith("photo_service:"))
async def handle_photographer_service(callback: CallbackQuery, state: FSMContext):
    """Выбор услуги фотографа — запись в БД с ценой из отдельной таблицы"""
    service_code = callback.data.split(":")[1]

    data = await state.get_data()
    vin = data.get("current_vin")
    vehicle_id = data.get("current_vehicle_id")

    if not vin:
        await callback.answer("⚠️ VIN не определён", show_alert=True)
        return

    user = await get_info_user_to_db(callback.from_user.id)
    photographer_id = callback.from_user.id
    photographer_name = f"{user.last_name} {user.first_name}"
    now = datetime.now()
    year = now.year
    month = now.month

    # 🔧 Получаем название и цену из ОТДЕЛЬНОЙ таблицы фотографов
    async with async_session() as session:
        try:
            repo = WorkRepository(session)
            full_code = f"photo_service:{service_code}"

            # 🔧 Получаем стоимость из таблицы work_costs_photographer
            work_cost = await repo.get_photographer_work_cost(full_code)

            if work_cost:
                service_name = work_cost.service_name
                price = work_cost.price
            else:
                # Фолбэк на словарь если запись не найдена
                service_name = PHOTOGRAPHER_SERVICES.get(service_code, "Неизвестно")
                price = PHOTOGRAPHER_DEFAULT_PRICES.get(service_code, 0)


            # Записываем работу в monthly_photographers
            await repo.add_photographer_work(
                photographer_id=photographer_id,
                photographer_name=photographer_name,
                vin=vin,
                vehicle_id=vehicle_id,
                service_code=full_code,
                service_name=service_name,
                price=price,
                year=year,
                month=month
            )

            await session.commit()
        except Exception as e:
            logger.error(f"❌ Ошибка записи работы фотографа: {e}")
            await session.rollback()
            raise
        finally:
            await session.close()
    await callback.message.edit_caption(caption=f"{callback.message.caption}\n"
                                                f"{service_name}",
                                        reply_markup=get_photographer_services_keyboard())

    await callback.answer(f"✅ {service_name} записана!")
