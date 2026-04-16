import os
from datetime import datetime

BOT_TOKEN = "5837320526:AAE2A0zNs08qzP4nkwUymAYM4ycUWBu2RBs"
MAXPOSTER_TOKEN = 'YXV0b3Zla19sYWRhQG1heHBvc3Rlci5ydTpzZERGNzYxIUdramhmMQ'

# Настройки запросов
MAXPOSTER_BASE_URL = "https://api.maxposter.ru/partners-api"

DATABASE_URL = f"sqlite+aiosqlite:///database/database.db"

# ⏱️ Интервал синхронизации (секунды)
SYNC_INTERVAL = 180  # 3 минуты

# Проверка токена при импорте (опционально)
if not MAXPOSTER_TOKEN or MAXPOSTER_TOKEN == "your_basic_auth_token_here":
    import warnings
    warnings.warn(
        "⚠️ MAXPOSTER_TOKEN не настроен! Укажи реальный токен в setting.py",
        RuntimeWarning
    )

PHOTO_ZONE = -1002035715739 # Фотозона
CHINA = -1002032745903 # Китайцы
GET_NEW_CAR = -1001955929220 # Поступление авто
PREPARATION = -1002064012672 # Подготовка
AWAIT_PREPARATION = -1002016278916 # Очередь на подготовку
ENGINE_NUMBER = -1001744801590 # Сверка номера ДВС
CURRENT_TUSK = -1002035715739 # Текущие задачи
DEJAVU = -1001869514246 # Дежавю
MAIN_ADMIN_ID = 1265203464 # Joker

TEST_CHANEL = -1002004087450


async def get_datetime():
    now = datetime.now()
    formatted_date = now.strftime("%d.%m.%Y %H:%M")
    return formatted_date
