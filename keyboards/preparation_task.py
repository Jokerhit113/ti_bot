from aiogram.utils.keyboard import InlineKeyboardBuilder


async def get_keyboard_preparation_task():
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Всё верно", callback_data="that_right")
    builder.button(text="❌ Написать заново", callback_data="delete_message")
    builder.adjust(1)
    return builder.as_markup()

async def start_preparation_task():
    builder = InlineKeyboardBuilder()
    builder.button(text="🛠 Взять в работу", callback_data="start_preparation")
    return builder.as_markup()

async def end_start_preparation_task():
    builder = InlineKeyboardBuilder()
    builder.button(text="🏁 Завершить Подготовку", callback_data="end_preparation")
    return builder.as_markup()

async def menu_preparation_task():
    builder = InlineKeyboardBuilder()
    builder.button(text="🛠 На Подготовку", callback_data="go_to_preparation")
    builder.button(text="🧼 На Мойку", callback_data="go_to_carwash")
    builder.button(text="🇨🇳 В Китай", callback_data="go_to_china")
    builder.button(text="📸 Рамки Фотозона", callback_data="go_to_photozone")
    builder.button(text="❌ Удалить запись", callback_data="delete_message")
    builder.adjust(1)
    return builder.as_markup()

