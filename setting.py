from pathlib import Path

import pytz

# BOT_TOKEN = "6087643706:AAHslk4SNmPnvNl_G3toMdRcvopv3gBjqAA"
BOT_TOKEN = "5837320526:AAE2A0zNs08qzP4nkwUymAYM4ycUWBu2RBs"
MAXPOSTER_TOKEN = 'YXV0b3Zla19sYWRhQG1heHBvc3Rlci5ydTpzZERGNzYxIUdramhmMQ'

# Настройки запросов
MAXPOSTER_BASE_URL = "https://api.maxposter.ru/partners-api"

# DATABASE_URL = f"sqlite+aiosqlite:///database/database.db"
# 🔧 Получаем абсолютный путь к корню проекта
BASE_DIR = Path(__file__).parent  # или Path(__file__).resolve().parent

# 🔧 Абсолютный путь к БД
DATABASE_URL = f"sqlite+aiosqlite:///{BASE_DIR / 'database' / 'database.db'}"
# ⏱️ Интервал синхронизации (секунды)
SYNC_INTERVAL = 180  # 3 минуты

# Проверка токена при импорте (опционально)
if not MAXPOSTER_TOKEN or MAXPOSTER_TOKEN == "your_basic_auth_token_here":
    import warnings
    warnings.warn(
        "⚠️ MAXPOSTER_TOKEN не настроен! Укажи реальный токен в setting.py",
        RuntimeWarning
    )

PHOTO_ZONE = -1002169782727 # Фотозона
CHINA = -1002032745903 # Китайцы
PREPARATION = -1002064012672 # Подготовка
AWAIT_PREPARATION = -1002016278916 # Очередь на подготовку
ENGINE_NUMBER = -1001744801590 # Сверка номера ДВС
DEJAVU = -1001869514246 # Дежавю
MAIN_ADMIN_ID = 1265203464 # Joker
CAR_WASH = -1002109300603 # Мойка

GET_NEW_CAR = -1001955929220 # Поступление авто
TEST_CHANEL = -1002004087450
CURRENT_TUSK = -1002035715739 # Текущие задачи

# 🕐 Часовой пояс Екатеринбурга (UTC+5)
YEKATERINBURG_TZ = pytz.timezone('Asia/Yekaterinburg')

# 🕐 Время ежедневных отчётов (часы)
REPORT_TIMES = [8, 12, 15, 18]

# 👥 Должности получателей отчётов
REPORT_POSITIONS = [
    "Главный Администратор",
    "Руководитель",
    "Менеджер по приёму",
    "Главный техник",
    "Фотограф"
]

# PHOTO_ZONE = -1002169782727 # Фотозона
# CHINA = -1002032745903 # Китайцы
# PREPARATION = -1002064012672 # Подготовка
# AWAIT_PREPARATION = -1002016278916 # Очередь на подготовку
# ENGINE_NUMBER = -1001744801590 # Сверка номера ДВС
# DEJAVU = -1001869514246 # Дежавю
# MAIN_ADMIN_ID = 1265203464 # Joker
# CAR_WASH = -1002109300603 # Мойка