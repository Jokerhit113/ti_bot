from aiogram.utils.keyboard import InlineKeyboardBuilder


async def start_photozone():
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Начать Фотосессию", callback_data="start_photozone")
    return builder.as_markup()

async def finish_photozone():
    builder = InlineKeyboardBuilder()
    builder.button(text="🏁 Завершить", callback_data="finish_photozone")
    return builder.as_markup()