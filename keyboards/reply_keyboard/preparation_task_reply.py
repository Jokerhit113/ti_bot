from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


async def get_services_reply_keyboard() -> ReplyKeyboardMarkup:
    """
    Reply-клавиатура с услугами автосервиса
    """
    # Первый ряд: 3 кнопки
    row1 = [
        KeyboardButton(text="🚿 Мойка"),
        KeyboardButton(text="🖼️ Рамки"),
        KeyboardButton(text="📸 Фото")
    ]

    # Второй ряд: 3 кнопки
    row2 = [
        KeyboardButton(text="🧹 Химчистка"),
        KeyboardButton(text="✨ Полировка"),
        KeyboardButton(text="🛞 Шиномонтаж")
    ]

    # Третий ряд: 3 кнопки
    row3 = [
        KeyboardButton(text="🎨 Покрас кузова"),
        KeyboardButton(text="🪟 Замена Лобового"),
        KeyboardButton(text="🪑 Снять Чехлы")
    ]

    # Четвёртый ряд: 1 кнопка
    row4 = [
        KeyboardButton(text="📋 Доп. Инфо")
    ]

    # Собираем клавиатуру
    keyboard = ReplyKeyboardMarkup(
        keyboard=[row1, row2, row3, row4],
        resize_keyboard=True,  # Автоматически подстраивает размер
        one_time_keyboard=False,  # Не скрывать после выбора
        input_field_placeholder="Выберите работы по автомобилю 👇"  # Подсказка в поле ввода
    )

    return keyboard