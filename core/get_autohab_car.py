import requests
from datetime import datetime

from setting import MAXPOSTER_TOKEN

today = datetime.today()
print(today)
default_value = "Данные не указаны"
# Ваши учетные данные
auth_token = MAXPOSTER_TOKEN
status = 'all'

# URL API для получения Данных по Vin коду
url = f'https://api.maxposter.ru/partners-api/vehicles/{status}'

# Заголовки запроса
headers = {
    'Authorization': f'Basic {auth_token}',
    'Content-Type': 'application/json'
}

# Тело запроса
data = {
    "limit": 100,
    "offset": 100,
    "filters": [
        {
            "fields": "acquisitionDate",
            "type": "between",
            "value": [
                "2023-01-01T00:00:00+03:00",
                f"{today}T23:59:09+03:00"

            ]
        }
    ],
    "orders": [
        "-id"
    ]
}

# Отправка POST запроса
response = requests.post(url, headers=headers, json=data)

if response.ok:
    # Обработка успешного ответа
    print('Список объявлений получен:')
    date = response.json()
    vehicles = date['data']['vehicles']
    count = 0

    for vehicle in vehicles:
        vin_value = vehicle['vin']  # Вин код автомобиля
        brand = vehicle['brand']['name']  # Марка автомобиля
        model = vehicle['model']['name']  # Модель автомобиля
        price = vehicle['price']  # Цена продажи автомобиля в объявлении
        count += 1
        print(brand, model, vin_value, price)
        print(f'Объявление № {count}')
else:
    print('Ошибка')