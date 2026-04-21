import pytz
from datetime import datetime

# 🔧 Часовой пояс Екатеринбурга (UTC+5)
YEKATERINBURG_TZ = pytz.timezone('Asia/Yekaterinburg')

def get_yekaterinburg_time() -> datetime:
    """
    Возвращает текущее время в часовом поясе Екатеринбурга
    """
    return datetime.now(YEKATERINBURG_TZ)


def format_datetime_yek(dt: datetime = None) -> str:
    """Форматирует дату и время для отображения"""
    if dt is None:
        dt = get_yekaterinburg_time()
    elif dt.tzinfo is None:
        dt = YEKATERINBURG_TZ.localize(dt)
    return dt.strftime('%d.%m.%Y %H:%M')


def format_date_yek(dt: datetime = None) -> str:
    """
    Форматирует только дату для Екатеринбурга
    Формат: "15.03.2026"
    """
    if dt is None:
        dt = get_yekaterinburg_time()
    elif dt.tzinfo is None:
        dt = YEKATERINBURG_TZ.localize(dt)

    return dt.strftime('%d.%m.%Y')



async def get_datetime() -> str:
    """Возвращает дату и время Екатеринбурга в строковом формате"""
    dt = datetime.now(YEKATERINBURG_TZ)
    return dt.strftime('%d.%m.%Y %H:%M')


def get_datetime_naive() -> datetime:
    """
    Возвращает timezone-aware datetime Екатеринбурга
    Для использования в БД и сравнениях
    """
    return datetime.now(YEKATERINBURG_TZ)


