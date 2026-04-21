# utils/report_generator.py
import logging
from datetime import datetime
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from sqlalchemy import select, extract, and_, func
from database.models import MonthlyWork, MonthlyPhotographer, EngineCheckLog
import pytz

logger = logging.getLogger(__name__)

# 🔧 Часовой пояс Екатеринбурга (UTC+5)
YEKATERINBURG_TZ = pytz.timezone('Asia/Yekaterinburg')

# ==================== СТИЛИ ДЛЯ EXCEL ====================

HEADER_FONT = Font(bold=True, size=12, color="FFFFFF")
HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
CELL_ALIGNMENT = Alignment(horizontal="left", vertical="center", wrap_text=True)
BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin")
)


def format_datetime_yek(dt: datetime) -> str:
    """
    Форматирует дату и время в часовом поясе Екатеринбурга
    Формат: "15.03.2026 14:30"
    """
    if dt is None:
        return ""

    # Если время без часового пояса — считаем что это UTC и конвертируем
    if dt.tzinfo is None:
        dt = pytz.utc.localize(dt)

    # Конвертируем в Екатеринбург
    yek_dt = dt.astimezone(YEKATERINBURG_TZ)
    return yek_dt.strftime('%d.%m.%Y %H:%M')


async def generate_full_report_excel(session, year: int, month: int) -> BytesIO:
    """
    Генерирует Excel отчёт по всем работам за месяц

    :param session: сессия БД
    :param year: год
    :param month: месяц
    :return: BytesIO объект с Excel файлом
    """
    wb = Workbook()

    # Удаляем стандартный лист
    wb.remove(wb.active)

    # ==================== ЛИСТ 1: Подготовщики ====================
    ws_preparers = wb.create_sheet("🔧 Подготовщики")
    await _create_preparers_sheet(session, ws_preparers, year, month)

    # ==================== ЛИСТ 2: Фотографы ====================
    ws_photographers = wb.create_sheet("📸 Фотографы")
    await _create_photographers_sheet(session, ws_photographers, year, month)

    # ==================== ЛИСТ 3: Сверка ДВС ====================
    ws_engine = wb.create_sheet("🔢 Сверка ДВС")
    await _create_engine_sheet(session, ws_engine, year, month)

    # ==================== ЛИСТ 4: Сводка ====================
    ws_summary = wb.create_sheet("📊 Сводка")
    await _create_summary_sheet(session, ws_summary, year, month)

    # Сохраняем в BytesIO
    output = BytesIO()
    wb.save(output)
    output.seek(0)

    logger.info(f"📊 Excel отчёт сгенерирован за {month:02d}.{year}")

    return output


async def _create_preparers_sheet(session, ws, year: int, month: int):
    """Создаёт лист с работами подготовщиков"""
    # Заголовки
    headers = [
        "Дата", "Подготовщик", "VIN", "Автомобиль", "Услуга", "Стоимость (₽)"
    ]

    # Стилизация заголовков
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = CELL_ALIGNMENT
        cell.border = BORDER

    # Получаем данные
    stmt = select(MonthlyWork).where(
        and_(
            MonthlyWork.year == year,
            MonthlyWork.month == month
        )
    ).order_by(MonthlyWork.completed_at.desc())

    result = await session.execute(stmt)
    works = result.scalars().all()

    # Заполняем данными
    total_price = 0
    for row_idx, work in enumerate(works, 2):
        # 🔧 Время Екатеринбурга
        ws.cell(row=row_idx, column=1, value=format_datetime_yek(work.completed_at))
        ws.cell(row=row_idx, column=2, value=work.preparer_name)
        ws.cell(row=row_idx, column=3, value=work.vin)
        ws.cell(row=row_idx, column=4, value=f"{work.vehicle_id or 'N/A'}")
        ws.cell(row=row_idx, column=5, value=work.service_name or "Не указана")
        ws.cell(row=row_idx, column=6, value=work.price or 0)

        total_price += work.price or 0

        # Применяем стили ко всем 6 колонкам
        for col in range(1, 7):
            ws.cell(row=row_idx, column=col).alignment = CELL_ALIGNMENT
            ws.cell(row=row_idx, column=col).border = BORDER

    # Итоговая строка
    total_row = len(works) + 2
    ws.cell(row=total_row, column=5, value="ИТОГО:")
    ws.cell(row=total_row, column=5).font = Font(bold=True)
    ws.cell(row=total_row, column=6, value=total_price)
    ws.cell(row=total_row, column=6).font = Font(bold=True)

    # Автоширина колонок
    ws.column_dimensions['A'].width = 18
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 20
    ws.column_dimensions['D'].width = 12
    ws.column_dimensions['E'].width = 35
    ws.column_dimensions['F'].width = 15


async def _create_photographers_sheet(session, ws, year: int, month: int):
    """Создаёт лист с работами фотографов"""
    headers = [
        "ID Объявления", "Дата", "Фотограф", "VIN", "Наименование работ", "Стоимость (₽)"
    ]

    # Стилизация заголовков
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = CELL_ALIGNMENT
        cell.border = BORDER

    # Получаем данные
    stmt = select(MonthlyPhotographer).where(
        and_(
            MonthlyPhotographer.year == year,
            MonthlyPhotographer.month == month
        )
    ).order_by(MonthlyPhotographer.photo_completed_at.desc())

    result = await session.execute(stmt)
    photos = result.scalars().all()

    # Заполняем данными
    total_price = 0
    for row_idx, photo in enumerate(photos, 2):
        ws.cell(row=row_idx, column=1, value=f"{photo.vehicle_id or 'N/A'}")
        # 🔧 ИСПРАВЛЕНО: photo_completed_at вместо completed_at
        ws.cell(row=row_idx, column=2, value=format_datetime_yek(photo.photo_completed_at))
        ws.cell(row=row_idx, column=3, value=photo.photographer_name)
        ws.cell(row=row_idx, column=4, value=photo.vin)
        ws.cell(row=row_idx, column=5, value=photo.service_name or "Фотосессия")
        ws.cell(row=row_idx, column=6, value=photo.price or 0)

        total_price += photo.price or 0

        # Применяем стили ко всем 6 колонкам
        for col in range(1, 7):
            ws.cell(row=row_idx, column=col).alignment = CELL_ALIGNMENT
            ws.cell(row=row_idx, column=col).border = BORDER

    # Итоговая строка
    total_row = len(photos) + 2
    ws.cell(row=total_row, column=4, value="ВСЕГО:")
    ws.cell(row=total_row, column=4).font = Font(bold=True)
    ws.cell(row=total_row, column=5, value=len(photos))
    ws.cell(row=total_row, column=5).font = Font(bold=True)
    ws.cell(row=total_row, column=6, value=total_price)
    ws.cell(row=total_row, column=6).font = Font(bold=True)

    # Автоширина колонок
    ws.column_dimensions['A'].width = 15  # ID Объявления
    ws.column_dimensions['B'].width = 18  # Дата
    ws.column_dimensions['C'].width = 20  # Фотограф
    ws.column_dimensions['D'].width = 20  # VIN
    ws.column_dimensions['E'].width = 35  # Наименование работ
    ws.column_dimensions['F'].width = 15  # Стоимость


async def _create_engine_sheet(session, ws, year: int, month: int):
    """Создаёт лист со сверками двигателя"""
    headers = [
        "Дата", "Проверивший", "VIN", "Автомобиль", "Результат"
    ]

    result_map = {
        "match": "✅ Соответствует",
        "not_match": "❌ Не соответствует",
        "unreadable": "⚠️ Не читаемый"
    }

    # Стилизация заголовков
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = CELL_ALIGNMENT
        cell.border = BORDER

    # Получаем данные
    stmt = select(EngineCheckLog).where(
        and_(
            extract('year', EngineCheckLog.checked_at) == year,
            extract('month', EngineCheckLog.checked_at) == month
        )
    ).order_by(EngineCheckLog.checked_at.desc())

    result = await session.execute(stmt)
    checks = result.scalars().all()

    # Заполняем данными
    for row_idx, check in enumerate(checks, 2):
        ws.cell(row=row_idx, column=1, value=format_datetime_yek(check.checked_at))
        ws.cell(row=row_idx, column=2, value=check.checker_name)
        ws.cell(row=row_idx, column=3, value=check.vin or "Без VIN")
        ws.cell(row=row_idx, column=4, value=f"{check.vehicle_id or 'N/A'}")
        ws.cell(row=row_idx, column=5, value=result_map.get(check.result, check.result))

        # Применяем стили
        for col in range(1, 6):
            ws.cell(row=row_idx, column=col).alignment = CELL_ALIGNMENT
            ws.cell(row=row_idx, column=col).border = BORDER

    # Итоговая строка
    total_row = len(checks) + 2
    ws.cell(row=total_row, column=4, value="ВСЕГО:")
    ws.cell(row=total_row, column=4).font = Font(bold=True)
    ws.cell(row=total_row, column=5, value=len(checks))
    ws.cell(row=total_row, column=5).font = Font(bold=True)

    # Автоширина колонок
    ws.column_dimensions['A'].width = 18
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 20
    ws.column_dimensions['D'].width = 12
    ws.column_dimensions['E'].width = 25


async def _create_summary_sheet(session, ws, year: int, month: int):
    """Создаёт сводный лист"""
    # Заголовок
    ws.merge_cells('A1:D1')
    title = ws.cell(row=1, column=1, value=f"ОТЧЁТ ЗА {month:02d}.{year}")
    title.font = Font(bold=True, size=16)
    title.alignment = Alignment(horizontal="center")

    # Получаем статистику

    # Подготовщики
    prep_stmt = select(
        func.count(MonthlyWork.id),
        func.sum(MonthlyWork.price)
    ).where(
        and_(
            MonthlyWork.year == year,
            MonthlyWork.month == month
        )
    )
    prep_result = await session.execute(prep_stmt)
    prep_row = prep_result.one()

    # Фотографы
    photo_stmt = select(
        func.count(MonthlyPhotographer.id)
    ).where(
        and_(
            MonthlyPhotographer.year == year,
            MonthlyPhotographer.month == month
        )
    )
    photo_result = await session.execute(photo_stmt)
    photo_count = photo_result.scalar() or 0

    # Сверки ДВС
    engine_stmt = select(
        func.count(EngineCheckLog.id)
    ).where(
        and_(
            extract('year', EngineCheckLog.checked_at) == year,
            extract('month', EngineCheckLog.checked_at) == month
        )
    )
    engine_result = await session.execute(engine_stmt)
    engine_count = engine_result.scalar() or 0

    # Заполняем сводку
    summary_data = [
        ("🔧 Всего работ подготовщиков:", prep_row[0] or 0),
        ("💰 Общая сумма:", f"{prep_row[1] or 0:,} ₽"),
        ("📸 Всего фотосессий:", photo_count),
        ("🔢 Всего сверок ДВС:", engine_count),
    ]

    for row_idx, (label, value) in enumerate(summary_data, 3):
        ws.cell(row=row_idx, column=1, value=label)
        ws.cell(row=row_idx, column=2, value=value)
        ws.cell(row=row_idx, column=1).font = Font(bold=True)

    ws.column_dimensions['A'].width = 35
    ws.column_dimensions['B'].width = 20