from aiogram.utils.keyboard import InlineKeyboardBuilder


async def start_china():
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Авто В Китае", callback_data="start_china")
    return builder.as_markup()

async def finish_china():
    builder = InlineKeyboardBuilder()
    builder.button(text="🏁 Забрать автомобиль", callback_data="finish_china")
    return builder.as_markup()