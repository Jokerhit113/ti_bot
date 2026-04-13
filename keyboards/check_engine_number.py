from aiogram.utils.keyboard import InlineKeyboardBuilder

async def get_keyboard_start_tusk_engine_number():
    builder = InlineKeyboardBuilder()
    builder.button(text="🔍 Сверить номер", callback_data="start_tusk_engine_number")
    return builder.as_markup()

async def get_keyboard_end_tusk_engine_number():
    builder = InlineKeyboardBuilder()
    builder.button(text="🏁 Завершить Сверку", callback_data="end_tusk_engine_number")
    return builder.as_markup()

async def get_keyboard_change_response():
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Соответствует", callback_data="respond")
    builder.button(text="❌ Не соответствует", callback_data="does_not_match")
    builder.button(text="⚠️ Не читаемый", callback_data="unreadable")
    builder.adjust(1)
    return builder.as_markup()
