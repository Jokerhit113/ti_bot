
def get_caption_stock_car(vehicle):
    mileage_text = f"{vehicle.mileage:,} км" if vehicle.mileage else "Не указан"
    price_text = f"{vehicle.price:,} ₽" if vehicle.price else "Не указана"
    acquisition_text = vehicle.acquisition_date[:10] if vehicle.acquisition_date else "Не указано"
    notice_text = vehicle.notice if vehicle.notice else "Нет"
    source_text = vehicle.source
    if source_text == "trade_in_new":
        source_text = "Trade In Новые"
    elif source_text == "trade_in_used":
        source_text = "Trade-in на Б/У"
    elif source_text == "buyout":
        source_text = "Выкуп"
    elif source_text == "commission":
        source_text = "Комиссия"
    elif source_text == "own":
        source_text = "Собственный Парк"
    elif source_text == "auction":
        source_text = "Аукцион"
    else:
        source_text = "Не указан"

    description = (
        f"🚗 <b>{vehicle.brand} {vehicle.model} {vehicle.modification}</b> ({vehicle.year})\n"
        f"📍 <b>Поступление:</b> {source_text}\n\n"  # ← Добавлено
        f"🏷️ <b>Статус:</b> {vehicle.status}\n"
        f"🔢 <b>VIN:</b> <code>{vehicle.vin}</code>\n"
        f"📏 <b>Пробег:</b> {mileage_text}\n"
        f"💰 <b>Цена:</b> {price_text}\n"
        f"📅 <b>Поступление:</b> {acquisition_text}\n"
        f"⏱️ <b>На складе:</b> {vehicle.days_on_stock} дн.\n"
        f"📝 <b>Заметки:</b> {notice_text}\n"
    )
    return description