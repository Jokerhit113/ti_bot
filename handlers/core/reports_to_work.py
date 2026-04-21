# handlers/reports_to_work.py
import logging
from datetime import datetime
from typing import Dict

from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select, func

from database.models import Vehicle
from database.session import async_session
from database.repositories.work_repo import WorkRepository
from handlers.admin_menu.report_generator import generate_full_report_excel
from keyboards.work_inline import (
    get_month_select_keyboard,
    get_preparers_list_keyboard,
    get_preparer_vin_detail_keyboard, get_photographer_detail_keyboard
)
from aiogram.types import BufferedInputFile

logger = logging.getLogger(__name__)
reports_to_work_router = Router()


@reports_to_work_router.callback_query(F.data == "work_reports")
async def handle_work_reports(callback: types.CallbackQuery, state: FSMContext):
    """Показать отчёты по работам"""
    now = datetime.now()
    await state.update_data(report_year=now.year, report_month=now.month)

    await callback.message.edit_text(
        f"📊 <b>Отчёты по работам</b>\n\nВыберите отчёт за {now.month:02d}.{now.year}:",
        reply_markup=get_month_select_keyboard(now.year, now.month),
        parse_mode="HTML"
    )
    await callback.answer()


@reports_to_work_router.callback_query(F.data == "report_preparers")
async def handle_preparers_report(callback: types.CallbackQuery, state: FSMContext):
    """Отчёт по подготовщикам с кнопкой детального просмотра"""
    data = await state.get_data()
    year = data.get("report_year", datetime.now().year)
    month = data.get("report_month", datetime.now().month)

    # 🔧 ИСПРАВЛЕНО: Явное закрытие сессии
    async with async_session() as session:
        try:
            repo = WorkRepository(session)
            summary = await repo.get_all_preparers_summary(year, month)

            # 🔧 Получаем количество сверок для каждого подготовщика
            for prep in summary:
                engine_checks = await repo.get_engine_checks_count(
                    prep['preparer_id'],
                    year,
                    month
                )
                prep['engine_checks'] = engine_checks
        finally:
            await session.close()

    if not summary:
        await callback.message.edit_text(
            f"📊 <b>Отчёт по подготовщикам</b>\n\n"
            f"📅 {month:02d}.{year}\n\nНет данных за этот период.",
            parse_mode="HTML"
        )
        return

    text = f"📊 <b>Отчёт по подготовщикам</b>\n\n📅 {month:02d}.{year}\n\n"

    for prep in sorted(summary, key=lambda x: -x['total_price']):
        text += f"👤 {prep['preparer_name']}\n"
        text += f"   🚗 Авто: {prep['total_vehicles']}\n"
        text += f"   🔧 Работ: {prep['total_works']}\n"
        text += f"   🔢 Сверок ДВС: {prep['engine_checks']}\n"  # 🔧 Добавлено
        text += f"   💰 Сумма: {prep['total_price']:,}₽\n\n"

    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📋 Подробно по каждому", callback_data="report_preparers_list")
    )
    builder.row(
        InlineKeyboardButton(text="🔙 Назад", callback_data="work_reports")
    )

    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )
    await callback.answer()


@reports_to_work_router.callback_query(F.data == "report_photographers")
async def handle_photographers_report(callback: types.CallbackQuery, state: FSMContext):
    """Отчёт по фотографам"""
    data = await state.get_data()
    year = data.get("report_year", datetime.now().year)
    month = data.get("report_month", datetime.now().month)

    # 🔧 ИСПРАВЛЕНО: Явное закрытие сессии
    async with async_session() as session:
        try:
            repo = WorkRepository(session)
            summary = await repo.get_all_preparers_summary(year, month)
        finally:
            await session.close()

    if not summary:
        await callback.message.edit_text(
            f"📸 <b>Отчёт по фотографам</b>\n\n"
            f"📅 {month:02d}.{year}\n\nНет данных за этот период.",
            parse_mode="HTML"
        )
        return

    text = f"📸 <b>Отчёт по фотографам</b>\n\n📅 {month:02d}.{year}\n\n"

    for photo in sorted(summary, key=lambda x: -x['total_photos']):
        text += f"📷 {photo['photographer_name']}\n"
        text += f"   🚗 Авто: {photo['total_vehicles']}\n"
        text += f"   📸 Фото: {photo['total_photos']}\n\n"

    await callback.message.edit_text(
        text,
        reply_markup=get_month_select_keyboard(year, month),
        parse_mode="HTML"
    )
    await callback.answer()


@reports_to_work_router.callback_query(F.data == "report_preparers_list")
async def handle_preparers_list(callback: types.CallbackQuery, state: FSMContext):
    """Показать список подготовщиков для выбора детального отчёта"""
    data = await state.get_data()
    year = data.get("report_year", datetime.now().year)
    month = data.get("report_month", datetime.now().month)

    # 🔧 ИСПРАВЛЕНО: Явное закрытие сессии
    async with async_session() as session:
        try:
            repo = WorkRepository(session)
            preparers = await repo.get_all_preparers_detailed_summary(year, month)
        finally:
            await session.close()

    if not preparers:
        await callback.message.edit_text(
            f"📊 <b>Подготовщики</b>\n\n"
            f"📅 {month:02d}.{year}\n\nНет данных за этот период.",
            parse_mode="HTML"
        )
        return

    text = f"📊 <b>Подготовщики за {month:02d}.{year}</b>\n\n"
    text += "Выберите подготовщика для детального отчёта:\n\n"

    for i, prep in enumerate(sorted(preparers, key=lambda x: -x['total_price']), 1):
        text += f"{i}. {prep['preparer_name']}\n"
        text += f"   🔧 Работ: {prep['total_works']} | 🔢 Сверок: {prep['engine_checks']} | 💰 {prep['total_price']:,}₽\n\n"  # 🔧 Добавлено

    await callback.message.edit_text(
        text,
        reply_markup=get_preparers_list_keyboard(year, month, preparers),
        parse_mode="HTML"
    )
    await callback.answer()


@reports_to_work_router.callback_query(F.data.startswith("report_preparer_detail:"))
async def handle_preparer_detail(callback: types.CallbackQuery, state: FSMContext):
    """Детальный отчёт по подготовщику с разбивкой по VIN"""
    parts = callback.data.split(":")
    preparer_id = int(parts[1])
    year = int(parts[2])
    month = int(parts[3])

    async with async_session() as session:
        try:
            repo = WorkRepository(session)

            preparers = await repo.get_all_preparers_detailed_summary(year, month)
            preparer_name = "Неизвестно"
            engine_checks = 0
            for p in preparers:
                if p['preparer_id'] == preparer_id:
                    preparer_name = p['preparer_name']
                    engine_checks = p['engine_checks']  # 🔧 Получаем количество сверок
                    break

            detailed_report = await repo.get_preparer_detailed_report(preparer_id, year, month)
        finally:
            await session.close()

    if not detailed_report:
        await callback.message.edit_text(
            f"📊 <b>Детальный отчёт</b>\n\n"
            f"👤 {preparer_name}\n"
            f"📅 {month:02d}.{year}\n\nНет данных за этот период.",
            parse_mode="HTML"
        )
        return

    text = f"📊 <b>Детальный отчёт</b>\n\n"
    text += f"👤 <b>Подготовщик:</b> {preparer_name}\n"
    text += f"📅 <b>Период:</b> {month:02d}.{year}\n\n"
    text += f"🚗 <b>Всего автомобилей:</b> {len(detailed_report)}\n"
    text += f"🔢 <b>Сверок двигателя:</b> {engine_checks}\n\n"  # 🔧 Добавлено

    for i, car in enumerate(detailed_report[:10], 1):
        vin_short = car['vin'][-6:]
        text += f"🔹 <b>Автомобиль #{i}</b>\n"
        text += f"   VIN: <code>...{vin_short}</code>\n"
        text += f"   📅 Даты: {', '.join(car['dates'][:3])}\n"
        text += f"   🔧 Работ: {len(car['works'])}\n"
        text += f"   💰 Сумма: {car['total_price']:,}₽\n\n"

    if len(detailed_report) > 10:
        text += f"⚠️ <i>Показано 10 из {len(detailed_report)} автомобилей</i>\n\n"

    total_sum = sum(car['total_price'] for car in detailed_report)
    text += f"💰 <b>Итого за месяц:</b> {total_sum:,}₽\n"

    builder = InlineKeyboardBuilder()

    for i, car in enumerate(detailed_report[:10], 1):
        vin_short = car['vin'][-6:]
        builder.row(
            InlineKeyboardButton(
                text=f"🔹 #{i} ...{vin_short} ({car['total_price']:,}₽)",
                callback_data=f"report_preparer_vin:{preparer_id}:{year}:{month}:{car['vin']}"
            )
        )

    builder.row(
        InlineKeyboardButton(
            text="🔙 К списку подготовщиков",
            callback_data="report_preparers_list"
        )
    )
    builder.row(
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="admin:menu")
    )

    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )
    await callback.answer()


@reports_to_work_router.callback_query(F.data.startswith("report_preparer_vin:"))
async def handle_preparer_vin_detail(callback: types.CallbackQuery, state: FSMContext):
    """Детальный отчёт по конкретному VIN подготовщика"""
    parts = callback.data.split(":")
    preparer_id = int(parts[1])
    year = int(parts[2])
    month = int(parts[3])
    vin = parts[4]

    async with async_session() as session:
        try:
            repo = WorkRepository(session)
            detailed_report = await repo.get_preparer_detailed_report(preparer_id, year, month)

            car_data = None
            for car in detailed_report:
                if car['vin'] == vin:
                    car_data = car
                    break
        finally:
            await session.close()

    if not car_data:
        await callback.message.edit_text(
            "❌ <b>Данные не найдены</b>",
            parse_mode="HTML"
        )
        return

    async with async_session() as session:
        try:
            repo = WorkRepository(session)
            preparers = await repo.get_all_preparers_detailed_summary(year, month)
            preparer_name = "Неизвестно"
            for p in preparers:
                if p['preparer_id'] == preparer_id:
                    preparer_name = p['preparer_name']
                    break
        finally:
            await session.close()

    text = f"📊 <b>Детальный отчёт по автомобилю</b>\n\n"
    text += f"👤 <b>Подготовщик:</b> {preparer_name}\n"
    text += f"🚗 <b>VIN:</b> <code>{vin}</code>\n\n"

    text += f"📅 <b>Даты выполнения работ:</b>\n"
    for date in car_data['dates']:
        text += f"   • {date}\n"
    text += "\n"

    text += f"🔧 <b>Список работ:</b>\n"
    for work in sorted(car_data['works'], key=lambda x: x['completed_at'], reverse=True):
        date_str = work['completed_at'].strftime('%d.%m.%Y %H:%M')
        price_str = f"{work['price']:,}₽" if work['price'] > 0 else "Бесплатно"
        text += f"   • {work['service_name']} — {price_str} ({date_str})\n"
    text += "\n"

    text += f"💰 <b>Сумма за работу:</b> {car_data['total_price']:,}₽\n"

    await callback.message.edit_text(
        text,
        reply_markup=get_preparer_vin_detail_keyboard(preparer_id, year, month),
        parse_mode="HTML"
    )
    await callback.answer()

# handlers/reports_to_work.py

@reports_to_work_router.callback_query(F.data == "report_current")
async def handle_report_current(callback: types.CallbackQuery, state: FSMContext):
    """Возврат к текущему месяцу"""
    now = datetime.now()
    await state.update_data(report_year=now.year, report_month=now.month)
    await callback.answer(f"📅 Отчёт за: {now.month}.{now.year}г.", show_alert=True)


@reports_to_work_router.callback_query(F.data.startswith("report_month:"))
async def handle_report_month_change(callback: types.CallbackQuery, state: FSMContext):
    """Переключение месяца в отчётах"""
    parts = callback.data.split(":")
    year = int(parts[1])
    month = int(parts[2])

    # Валидация месяца
    if month < 1:
        month = 12
        year -= 1
    elif month > 12:
        month = 1
        year += 1

    # Сохраняем выбранный период в состояние
    await state.update_data(report_year=year, report_month=month)

    # Обновляем клавиатуру с новым месяцем
    await callback.message.edit_text(
        f"📊 <b>Отчёты по работам</b>\n\n"
        f"Выберите отчёт за {month:02d}.{year}:",
        reply_markup=get_month_select_keyboard(year, month),
        parse_mode="HTML"
    )
    await callback.answer()


# handlers/reports_to_work.py

@reports_to_work_router.callback_query(F.data.startswith("get_full_report:"))
async def handle_get_full_report(callback: types.CallbackQuery, state: FSMContext):
    """
    Генерация и отправка Excel отчёта
    Формат: get_full_report:{year}:{month}
    """
    parts = callback.data.split(":")
    year = int(parts[1])
    month = int(parts[2])

    await callback.answer("📊 Формирую отчёт...", show_alert=True)

    try:
        async with async_session() as session:
            try:

                excel_file = await generate_full_report_excel(session, year, month)
                month_name = datetime(year, month, 1).strftime("%B_%Y")
                filename = f"report_{month_name}.xlsx"

                # 🔧 Читаем данные из BytesIO и создаём BufferedInputFile
                file_bytes = excel_file.getvalue()  # 🔧 getvalue() вместо read()

                await callback.message.answer_document(
                    document=BufferedInputFile(file_bytes, filename=filename),  # 🔧 BufferedInputFile!
                    caption=(
                        f"📊 <b>Отчёт за {month:02d}.{year}</b>\n\n"
                        f"Файл содержит:\n"
                        f"🔧 Подготовщики (работы и суммы)\n"
                        f"📸 Фотографы (фотосессии)\n"
                        f"🔢 Сверка ДВС\n"
                        f"📊 Сводная статистика"
                    ),
                    parse_mode="HTML"
                )
            finally:
                await session.close()

    except Exception as e:
        logger.error(f"Ошибка генерации отчёта: {e}")
        # 🔧 Экранируем сообщение об ошибке
        error_msg = str(e).replace("<", "&lt;").replace(">", "&gt;")
        await callback.message.answer(
            f"❌ <b>Ошибка генерации отчёта</b>\n\n"
            f"{type(e).__name__}: {error_msg}",
            parse_mode="HTML"
        )

# ==================== ОТЧЁТЫ ПО ФОТОГРАФАМ ====================

@reports_to_work_router.callback_query(F.data == "report_photographers_list")
async def handle_photographers_list(callback: types.CallbackQuery, state: FSMContext):
    """Показать список фотографов для выбора детального отчёта"""
    data = await state.get_data()
    year = data.get("report_year", datetime.now().year)
    month = data.get("report_month", datetime.now().month)

    async with async_session() as session:
        try:
            repo = WorkRepository(session)
            photographers = await repo.get_all_photographers_detailed_summary(year, month)
        finally:
            await session.close()

    if not photographers:
        await callback.message.edit_text(
            f"📸 <b>Фотографы</b>\n\n"
            f"📅 {month:02d}.{year}\n\n"
            "Нет данных за этот период.",
            parse_mode="HTML"
        )
        return

    text = f"📸 <b>Фотографы за {month:02d}.{year}</b>\n\n"
    text += "Выберите фотографа для детального отчёта:\n\n"

    for i, photo in enumerate(sorted(photographers, key=lambda x: -x['total_price']), 1):
        text += f"{i}. {photo['photographer_name']}\n"
        text += f"   📸 Работ: {photo['total_works']} | 💰 {photo['total_price']:,}₽\n\n"

    # Создаём клавиатуру с фотографами
    builder = InlineKeyboardBuilder()
    for photo in photographers:
        builder.row(
            InlineKeyboardButton(
                text=f"📸 {photo['photographer_name']} ({photo['total_works']} работ)",
                callback_data=f"report_photographer_detail:{photo['photographer_id']}:{year}:{month}"
            )
        )

    builder.row(
        InlineKeyboardButton(text="🔙 Назад к отчётам", callback_data="work_reports")
    )

    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )
    await callback.answer()


@reports_to_work_router.callback_query(F.data.startswith("report_photographer_detail:"))
async def handle_photographer_detail(callback: types.CallbackQuery, state: FSMContext):
    """Детальный отчёт по фотографу с разбивкой по VIN"""
    parts = callback.data.split(":")
    photographer_id = int(parts[1])
    year = int(parts[2])
    month = int(parts[3])

    async with async_session() as session:
        try:
            repo = WorkRepository(session)

            # Получаем имя фотографа
            photographers = await repo.get_all_photographers_detailed_summary(year, month)
            photographer_name = "Неизвестно"
            for p in photographers:
                if p['photographer_id'] == photographer_id:
                    photographer_name = p['photographer_name']
                    break

            # Получаем детальный отчёт
            detailed_report = await repo.get_photographer_detailed_report(photographer_id, year, month)
        finally:
            await session.close()

    if not detailed_report:
        await callback.message.edit_text(
            f"📸 <b>Детальный отчёт</b>\n\n"
            f"📷 {photographer_name}\n"
            f"📅 {month:02d}.{year}\n\n"
            "Нет данных за этот период.",
            parse_mode="HTML"
        )
        return

    text = f"📸 <b>Детальный отчёт</b>\n\n"
    text += f"📷 <b>Фотограф:</b> {photographer_name}\n"
    text += f"📅 <b>Период:</b> {month:02d}.{year}\n\n"
    text += f"🚗 <b>Всего автомобилей:</b> {len(detailed_report)}\n\n"

    for i, car in enumerate(detailed_report[:10], 1):
        vin_short = car['vin'][-6:]
        text += f"🔹 <b>Автомобиль #{i}</b>\n"
        text += f"   VIN: <code>...{vin_short}</code>\n"
        text += f"   📅 Даты: {', '.join(car['dates'][:3])}\n"
        text += f"   📸 Работ: {len(car['works'])}\n"
        text += f"   💰 Сумма: {car['total_price']:,}₽\n\n"

    if len(detailed_report) > 10:
        text += f"⚠️ <i>Показано 10 из {len(detailed_report)} автомобилей</i>\n\n"

    total_sum = sum(car['total_price'] for car in detailed_report)
    text += f"💰 <b>Итого за месяц:</b> {total_sum:,}₽\n"

    # Клавиатура с VIN
    builder = InlineKeyboardBuilder()
    for i, car in enumerate(detailed_report[:10], 1):
        vin_short = car['vin'][-6:]
        builder.row(
            InlineKeyboardButton(
                text=f"🔹 #{i} ...{vin_short} ({car['total_price']:,}₽)",
                callback_data=f"report_photographer_vin:{photographer_id}:{year}:{month}:{car['vin']}"
            )
        )

    builder.row(
        InlineKeyboardButton(text="🔙 К списку фотографов", callback_data="report_photographers_list")
    )
    builder.row(
        InlineKeyboardButton(text="🏠 Главное меню", callback_data="admin:menu")
    )

    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )
    await callback.answer()


@reports_to_work_router.callback_query(F.data.startswith("report_photographer_vin:"))
async def handle_photographer_vin_detail(callback: types.CallbackQuery, state: FSMContext):
    """Детальный отчёт по конкретному VIN фотографа"""
    parts = callback.data.split(":")
    photographer_id = int(parts[1])
    year = int(parts[2])
    month = int(parts[3])
    vin = parts[4]

    async with async_session() as session:
        try:
            repo = WorkRepository(session)
            detailed_report = await repo.get_photographer_detailed_report(photographer_id, year, month)

            car_data = None
            for car in detailed_report:
                if car['vin'] == vin:
                    car_data = car
                    break
        finally:
            await session.close()

    if not car:
        await callback.message.edit_text(
            "❌ <b>Данные не найдены</b>",
            parse_mode="HTML"
        )
        return

    async with async_session() as session:
        try:
            repo = WorkRepository(session)
            photographers = await repo.get_all_photographers_detailed_summary(year, month)
            photographer_name = "Неизвестно"
            for p in photographers:
                if p['photographer_id'] == photographer_id:
                    photographer_name = p['photographer_name']
                    break
        finally:
            await session.close()

    text = f"📸 <b>Детальный отчёт по автомобилю</b>\n\n"
    text += f"📷 <b>Фотограф:</b> {photographer_name}\n"
    text += f"🚗 <b>VIN:</b> <code>{vin}</code>\n\n"

    text += f"📅 <b>Даты выполнения работ:</b>\n"
    for date in car_data['dates']:
        text += f"   • {date}\n"
    text += "\n"

    text += f"📸 <b>Список работ:</b>\n"
    for work in sorted(car_data['works'], key=lambda x: x['completed_at'], reverse=True):
        date_str = work['completed_at'].strftime('%d.%m.%Y %H:%M')
        price_str = f"{work['price']:,}₽" if work['price'] > 0 else "Бесплатно"
        text += f"   • {work['service_name']} — {price_str} ({date_str})\n"
    text += "\n"

    text += f"💰 <b>Сумма за работу:</b> {car_data['total_price']:,}₽\n"

    await callback.message.edit_text(
        text,
        reply_markup=get_photographer_detail_keyboard(photographer_id, year, month, vin),
        parse_mode="HTML"
    )
    await callback.answer()


# database/repositories/vehicle_repo.py (добавь в класс VehicleRepository)

async def get_stock_statistics(self) -> Dict:
    """
    Получить статистику по складу

    :return: dict со статистикой
    """
    # Всего автомобилей
    total_stmt = select(func.count(Vehicle.id))
    total_result = await self.session.execute(total_stmt)
    total = total_result.scalar() or 0

    # В продаже
    in_sale_stmt = select(func.count(Vehicle.id)).where(Vehicle.is_in_sale == True)
    in_sale_result = await self.session.execute(in_sale_stmt)
    in_sale = in_sale_result.scalar() or 0

    # Не в продаже (группировка по статусам)
    not_in_sale_stmt = select(
        Vehicle.status,
        func.count(Vehicle.id).label('count')
    ).where(Vehicle.is_in_sale == False).group_by(Vehicle.status)

    not_in_sale_result = await self.session.execute(not_in_sale_stmt)
    status_counts = {row.status: row.count for row in not_in_sale_result.all()}

    # Маппинг статусов MaxPoster на понятные названия
    status_map = {
        "content_preparation": "📸 Подготовка контента",
        "repair": "🔧 Ремонт",
        "preparation": "⚙️ Подготовка",
        "reserve": "🔒 Резерв",
        "logistics": "🛤 Логистика",
        "legal": "🚨 Юридические проблемы",
        "problems": "🧾 Прочие проблемы",
    }

    # Формируем отчёт
    report = {
        "total": total,
        "in_sale": in_sale,
        "not_in_sale": total - in_sale,
        "statuses": {}
    }

    for status_key, status_name in status_map.items():
        report["statuses"][status_name] = status_counts.get(status_key, 0)

    return report