from datetime import datetime
import logging

from aiogram import Router, F
from aiogram.fsm.context import FSMContext

from aiogram.types import CallbackQuery, InlineKeyboardMarkup

from database.repositories.work_repo import WorkRepository
from database.session import async_session
from keyboards.preparation_work_kb import (
    get_services_categories_keyboard,
    get_service_category_keyboard
)

preparation_work_router = Router()
logger = logging.getLogger(__name__)

SERVICE_CATEGORIES = {
    "cleaning": [
        ("🚗 Химчистка салона", "service:cleaning_standard"),
        ("🚙 Химчистка салона сложная", "service:cleaning_complex"),
        ("🪑 Химчистка пола", "service:cleaning_floor"),
        ("🪑 Химчистка пола слож.", "service:cleaning_floor_2"),
        ("☁️ Химчистка потолка", "service:cleaning_ceiling"),
        ("☁️ Химчистка потолка слож.", "service:cleaning_ceiling_2"),
    ],
    "polish": [
        ("🌟 Полировка кузова", "service:polish_body"),
        ("🌟🌟 Полировка кузова сложная", "service:polish_body_complex"),
        ("🌟🌟🌟 Полировка кузова с финиш.", "service:polish_body_complex_finish"),
        ("💡 Полировка фар", "service:polish_headlights"),
        ("🧹 Удаление битума", "service:remove_bitumen"),
        ("🧽 Чистка почек", "service:clean_kidneys"),
    ],
    "painting": [
        ("⚙️ Покраска дисков", "service:paint_disks"),
        ("⚙️ Покраска дисков с подг.", "service:paint_disks_prep"),
        ("🔧 Покраска арок", "service:paint_arches"),
        ("🔧 Покраска арок с подг.", "service:paint_arches_prep"),
        ("🚪 Покраска порогов", "service:paint_sills"),
        ("🚪 Покраска порогов с подг.", "service:paint_sills_prep"),
        ("🥁 Покраска барабанов", "service:paint_drums"),
        ("🚛 Покраска фаркопа", "service:paint_towbar"),
    ],
    "maintenance": [
        ("🕯️ Замена свечей", "service:replace_spark_plugs"),
        ("⚡ Замена катушек", "service:replace_coils"),
        ("💡 Замена лампочек", "service:replace_bulbs"),
        ("🔍 Диагностика", "service:diagnostics"),
        ("📷 Эндоскопия", "service:endoscopy"),
        ("🛠 Замер компрессии", "service:compression_measurement"),
    ],
    "tires": [
        ("🔢 Шиномонтаж x1", "service:tire_x1"),
        ("🔢 Шиномонтаж x0,5", "service:tire_x05"),
        ("🔢 Шиномонтаж x2", "service:tire_x2"),
    ],
    "other": [
        ("🧼 Чистка литых дисков", "service:clean_rims"),
        ("🪑 Снятие/Установка чехлов", "service:covers_remove_install"),
        ("🦟 Снятие/Установка мухобойки", "service:deflector_remove_install"),
        ("🔧 Восстановление пластика", "service:restore_plastic"),
    ],
}

@preparation_work_router.callback_query(F.data == "end_preparation")
async def start_preparation_work(callback: CallbackQuery, state: FSMContext):
    """Начало записи работ по подготовке"""
    await state.clear()
    text_caption = callback.message.caption
    vin = None
    for line in text_caption.split('\n'):
        if '🔢 VIN:' in line:
            vin = line.split('🔢 VIN:')[1].strip()
            break
    await state.update_data(current_vin=vin)
    await callback.message.edit_reply_markup(reply_markup=await get_services_categories_keyboard())
    await callback.answer()


@preparation_work_router.callback_query(F.data.startswith("category:"))
async def handle_work_category(callback: CallbackQuery, state: FSMContext):
    """Выбор категории работ"""
    category = callback.data.split(":")[1]
    await state.update_data(work_category=category)
    await callback.message.edit_reply_markup(reply_markup=await get_service_category_keyboard(category))
    await callback.answer()


@preparation_work_router.callback_query(F.data.startswith("service:"))
async def handle_service_select(callback: CallbackQuery, state: FSMContext):
    """Выбор услуги — запись работы в БД"""
    service_code = callback.data.split(":")[1]
    service_name = await get_name_preparation_work(service_code)

    data = await state.get_data()

    text_caption = callback.message.caption or ""
    vin = None
    for line in text_caption.split('\n'):
        if '🔢 VIN:' in line:
            vin = line.split('🔢 VIN:')[1].strip()
            break

    vehicle_id = data.get("current_vehicle_id")

    if not vin:
        await callback.answer("⚠️ VIN не определён", show_alert=True)
        return

    preparer_id = callback.from_user.id
    preparer_name = callback.from_user.first_name
    now = datetime.now()
    year = now.year
    month = now.month

    # 🔧 ИСПРАВЛЕНО: Явное закрытие сессии
    async with async_session() as session:
        try:
            repo = WorkRepository(session)
            work_cost = await repo.get_work_cost(f"service:{service_code}")
            price = work_cost.price if work_cost else 0

            await repo.add_work(
                preparer_id=preparer_id,
                preparer_name=preparer_name,
                vin=vin,
                vehicle_id=vehicle_id,
                service_code=f"service:{service_code}",
                service_name=service_name,
                price=price,
                year=year,
                month=month
            )

            await session.commit()
        except Exception as e:
            logger.error(f"Ошибка записи работы: {e}")
            await session.rollback()
            raise
        finally:
            await session.close()  # 🔧 Явное закрытие

    await callback.message.edit_caption(
        caption=f"{callback.message.caption}\n🔸{service_name}",
        reply_markup=await get_services_categories_keyboard()
    )
    await callback.answer(f"✅ Добавлено: {service_name}")


@preparation_work_router.callback_query(F.data == "services_categories")
async def show_categories(callback: CallbackQuery):
    """Показать категории"""
    await callback.message.edit_reply_markup(
        reply_markup=await get_services_categories_keyboard()
    )
    await callback.answer()

@preparation_work_router.callback_query(F.data.startswith("category:"))
async def show_category_services(callback: CallbackQuery):
    """Показать услуги категории"""
    category = callback.data.split(":")[1]
    await callback.message.edit_reply_markup(
        reply_markup=await get_service_category_keyboard(category)
    )
    await callback.answer()

@preparation_work_router.callback_query(F.data.startswith("service:"))
async def change_service(callback: CallbackQuery):
    name = await get_name_preparation_work(callback.data.split(":")[1])
    await callback.message.edit_caption(caption=f"{callback.message.caption}\n"
                                        f"🔸{name}",
                                        reply_markup=await get_services_categories_keyboard())
    await callback.answer(f"Добавлено: {name}")


async def get_name_preparation_work(name: str) -> str:
    """
    Преобразует код услуги в человекочитаемое название

    :param name: код услуги (например, "cleaning_standard")
    :return: название услуги (например, "Химчистка салона")
    """
    services_map = {
        # 🧹 Химчистка
        "cleaning_standard": "Химчистка салона",
        "cleaning_complex": "Химчистка салона сложная",
        "cleaning_floor": "Химчистка пола",
        "cleaning_floor_2": "Химчистка пола слож.",
        "cleaning_ceiling": "Химчистка потолка",
        "cleaning_ceiling_2": "Химчистка потолка слож.",

        # ✨ Полировка
        "polish_body": "Полировка кузова",
        "polish_body_complex": "Полировка кузова сложная",
        "polish_body_complex_finish": "Полировка кузова с финиш.",
        "polish_headlights": "Полировка фар",

        # 🎨 Покраска
        "paint_disks": "Покраска дисков",
        "paint_disks_prep": "Покраска дисков с подг.",
        "paint_arches": "Покраска арок",
        "paint_arches_prep": "Покраска арок с подг.",
        "paint_sills": "Покраска порогов",
        "paint_sills_prep": "Покраска порогов с подг.",
        "paint_drums": "Покраска барабанов",
        "paint_towbar": "Покраска фаркопа",

        # 🔧 Техническое обслуживание
        "replace_spark_plugs": "Замена свечей",
        "replace_coils": "Замена катушек",
        "replace_bulbs": "Замена лампочек",
        "diagnostics": "Диагностика",
        "endoscopy": "Эндоскопия",
        "compression_measurement": "Замер компрессии",

        # 🛞 Шиномонтаж
        "tire_x1": "Шиномонтаж x1",
        "tire_x05": "Шиномонтаж x0,5",
        "tire_x2": "Шиномонтаж x2",
        "clean_rims": "Чистка литых дисков",

        # 🧽 Прочие услуги
        "remove_bitumen": "Удаление битума",
        "clean_kidneys": "Чистка почек",
        "covers_remove_install": "Снятие/Установка чехлов",
        "deflector_remove_install": "Снятие/Установка мухобойки",
        "restore_plastic": "Восстановление пластика",
    }

    return services_map.get(name, f"❓ Неизвестная услуга ({name})")

