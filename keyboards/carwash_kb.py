from aiogram.utils.keyboard import InlineKeyboardBuilder


async def menu_carwash_task():
    builder = InlineKeyboardBuilder()
    builder.button(text="💦 Экспресс", callback_data="carwash:express")
    builder.button(text="💧 Перемыв", callback_data="carwash:washing")
    builder.button(text="🧽 Полностью с ДВС", callback_data="carwash:complex")
    builder.button(text="🧼Полностью Без ДВС", callback_data="carwash:complex_not_dvs")
    builder.button(text="📤 Отправить", callback_data="carwash_push")

    builder.adjust(1)
    return builder.as_markup()

async def start_carwash():
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Начать Мойку", callback_data="start_carwash")
    return builder.as_markup()

async def finish_carwash():
    builder = InlineKeyboardBuilder()
    builder.button(text="🏁 Завершить Мойку", callback_data="finish_carwash")
    return builder.as_markup()