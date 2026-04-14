from aiogram import Router, F

from aiogram.types import CallbackQuery, InlineKeyboardMarkup
from keyboards.preparation_work_kb import (
    get_services_categories_keyboard,
    get_service_category_keyboard
)

preparation_work_router = Router()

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

