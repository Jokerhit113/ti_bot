# keyboards/main_menu_inline.py
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


async def get_service_category_keyboard(category: str) -> InlineKeyboardMarkup:
    """
    Клавиатура для конкретной категории услуг

    :param category: название категории (cleaning, polish, painting, maintenance, tires, other)
    """
    builder = InlineKeyboardBuilder()

    categories = {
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

    services = categories.get(category, [])

    for text, callback in services:
        builder.row(InlineKeyboardButton(text=text, callback_data=callback))

    builder.row(InlineKeyboardButton(text="🔙 Назад к категориям", callback_data="services_categories"))

    return builder.as_markup()


async def get_services_categories_keyboard() -> InlineKeyboardMarkup:
    """
    Клавиатура с категориями услуг (для выбора категории)
    """
    builder = InlineKeyboardBuilder()

    builder.row(InlineKeyboardButton(text="🧹 Химчистка", callback_data="category:cleaning"))
    builder.row(InlineKeyboardButton(text="✨ Полировка", callback_data="category:polish"))
    builder.row(InlineKeyboardButton(text="🎨 Покраска", callback_data="category:painting"))
    builder.row(InlineKeyboardButton(text="🔧 Тех. обслуживание", callback_data="category:maintenance"))
    builder.row(InlineKeyboardButton(text="🛞 Шиномонтаж", callback_data="category:tires"))
    builder.row(InlineKeyboardButton(text="🧽 Прочие услуги", callback_data="category:other"))
    builder.row(InlineKeyboardButton(text="✅ Завершить", callback_data="preparation_is_completed"))

    return builder.as_markup()