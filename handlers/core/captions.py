
def get_caption_stock_car(vehicle):
    mileage_text = f"{vehicle.mileage:,} км" if vehicle.mileage else "Не указан"
    price_text = f"{vehicle.price:,} ₽" if vehicle.price else "Не указана"
    acquisition_text = vehicle.acquisition_date[:10] if vehicle.acquisition_date else "Не указано"
    if vehicle.complectation == "Не указана":
        complectation = " "
    else:
        complectation = vehicle.complectation
    contract_type = vehicle.contract_type
    if contract_type == "trade_in_new":
        contract_type = "Trade In Новые"
    elif contract_type == "trade_in_used":
        contract_type = "Trade-in на Б/У"
    elif contract_type == "buyout":
        contract_type = "Выкуп"
    elif contract_type == "commission":
        contract_type = "Комиссия"
    elif contract_type == "own":
        contract_type = "Собственный Парк"
    elif contract_type == "auction":
        contract_type = "Аукцион"
    else:
        contract_type = "Не указан"

    description = (
        f"🚗 <b>{vehicle.brand} {vehicle.model} {vehicle.modification}</b> <i>{complectation}</i> ({vehicle.year})\n"
        f"📍 <b>Поступление:</b> {contract_type}\n\n"  # ← Добавлено
        f"🏷️ <b>Статус:</b> {vehicle.status}\n"
        f"🔢 <b>VIN:</b> <code>{vehicle.vin}</code>\n"
        f"📏 <b>Пробег:</b> {mileage_text}\n"
        f"💰 <b>Цена:</b> {price_text}\n\n"
        f"📅 <b>Поступление:</b> {acquisition_text}\n"
        f"⏱️ <b>На складе:</b> {vehicle.days_on_stock} дн.\n"
    )
    return description