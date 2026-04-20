# handlers/work_tracking.py
import logging
from datetime import datetime
from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.enums import ParseMode
from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from database.session import async_session
from database.repositories.work_repo import WorkRepository
from handlers.admin_menu.report_generator import generate_full_report_excel
from handlers.core.get_info_user_to_db import get_info_user_to_db
from keyboards.preparation_work_kb import get_services_categories_keyboard, get_service_category_keyboard
from keyboards.work_inline import (
    get_month_select_keyboard,
    get_preparers_list_keyboard,
    get_preparer_vin_detail_keyboard
)
from services.maxposter_api import MaxPosterAPI

from setting import get_datetime, AWAIT_PREPARATION, MAXPOSTER_TOKEN
from keyboards.preparation_task import menu_preparation_task
from aiogram.types import BufferedInputFile

logger = logging.getLogger(__name__)
work_tracking_router = Router()

SERVICE_CATEGORIES = {
    "cleaning": [
        ("🚗 Химчистка салона", "service:cleaning_standard"),
        ("🚙 Химчистка салона сложная", "service:cleaning_complex"),
        ("🪑 Химчистка пола", "service:cleaning_floor"),
        ("🪑 Химчистка пола слож.", "service:cleaning_floor_2"),
        ("☁️ Химчистка потолка", "service:cleaning_ceiling"),
        ("☁️ Химчистка потолка слож.", "service:cleaning_ceiling_2"),
    ],
    "polish": [
        ("🌟 Полировка кузова", "service:polish_body"),
        ("🌟🌟 Полировка кузова сложная", "service:polish_body_complex"),
        ("🌟🌟🌟 Полировка кузова с финиш.", "service:polish_body_complex_finish"),
        ("💡 Полировка фар", "service:polish_headlights"),
        ("🧹 Удаление битума", "service:remove_bitumen"),
        ("🧽 Чистка почек", "service:clean_kidneys"),
    ],
    "painting": [
        ("⚙️ Покраска дисков", "service:paint_disks"),
        ("⚙️ Покраска дисков с подг.", "service:paint_disks_prep"),
        ("🔧 Покраска арок", "service:paint_arches"),
        ("🔧 Покраска арок с подг.", "service:paint_arches_prep"),
        ("🚪 Покраска порогов", "service:paint_sills"),
        ("🚪 Покраска порогов с подг.", "service:paint_sills_prep"),
        ("🥁 Покраска барабанов", "service:paint_drums"),
        ("🚛 Покраска фаркопа", "service:paint_towbar"),
    ],
    "maintenance": [
        ("🕯️ Замена свечей", "service:replace_spark_plugs"),
        ("⚡ Замена катушек", "service:replace_coils"),
        ("💡 Замена лампочек", "service:replace_bulbs"),
        ("🔍 Диагностика", "service:diagnostics"),
        ("📷 Эндоскопия", "service:endoscopy"),
        ("🛠 Замер компрессии", "service:compression_measurement"),
    ],
    "tires": [
        ("🔢 Шиномонтаж x1", "service:tire_x1"),
        ("🔢 Шиномонтаж x0,5", "service:tire_x05"),
        ("🔢 Шиномонтаж x2", "service:tire_x2"),
    ],
    "other": [
        ("🧼 Чистка литых дисков", "service:clean_rims"),
        ("🪑 Снятие/Установка чехлов", "service:covers_remove_install"),
        ("🦟 Снятие/Установка мухобойки", "service:deflector_remove_install"),
        ("🔧 Восстановление пластика", "service:restore_plastic"),
    ],
}


def get_name_preparation_work(name: str) -> str:
    """Преобразует код услуги в название"""
    services_map = {
        "cleaning_standard": "Химчистка салона",
        "cleaning_complex": "Химчистка салона сложная",
        "cleaning_floor": "Химчистка пола",
        "cleaning_floor_2": "Химчистка пола слож.",
        "cleaning_ceiling": "Химчистка потолка",
        "cleaning_ceiling_2": "Химчистка потолка слож.",
        "polish_body": "Полировка кузова",
        "polish_body_complex": "Полировка кузова сложная",
        "polish_body_complex_finish": "Полировка кузова с финиш.",
        "polish_headlights": "Полировка фар",
        "paint_disks": "Покраска дисков",
        "paint_disks_prep": "Покраска дисков с подг.",
        "paint_arches": "Покраска арок",
        "paint_arches_prep": "Покраска арок с подг.",
        "paint_sills": "Покраска порогов",
        "paint_sills_prep": "Покраска порогов с подг.",
        "paint_drums": "Покраска барабанов",
        "paint_towbar": "Покраска фаркопа",
        "replace_spark_plugs": "Замена свечей",
        "replace_coils": "Замена катушек",
        "replace_bulbs": "Замена лампочек",
        "diagnostics": "Диагностика",
        "endoscopy": "Эндоскопия",
        "compression_measurement": "Замер компрессии",
        "tire_x1": "Шиномонтаж x1",
        "tire_x05": "Шиномонтаж x0,5",
        "tire_x2": "Шиномонтаж x2",
        "clean_rims": "Чистка литых дисков",
        "remove_bitumen": "Удаление битума",
        "clean_kidneys": "Чистка почек",
        "covers_remove_install": "Снятие/Установка чехлов",
        "deflector_remove_install": "Снятие/Установка мухобойки",
        "restore_plastic": "Восстановление пластика",
    }
    return services_map.get(name, f"❓ Неизвестная услуга ({name})")


@work_tracking_router.callback_query(F.data == "end_preparation")
async def start_preparation_work(callback: types.CallbackQuery, state: FSMContext):
    """Начало записи работ по подготовке"""
    await state.clear()
    text_caption = callback.message.caption
    vin = None
    for line in text_caption.split('\n'):
        if '🔢 VIN:' in line:
            vin = line.split('🔢 VIN:')[1].strip()
            break
    await state.update_data(current_vin=vin)
    await callback.message.edit_reply_markup(reply_markup=await get_services_categories_keyboard())
    await callback.answer()


@work_tracking_router.callback_query(F.data.startswith("category:"))
async def handle_work_category(callback: types.CallbackQuery, state: FSMContext):
    """Выбор категории работ"""
    category = callback.data.split(":")[1]
    await state.update_data(work_category=category)
    await callback.message.edit_reply_markup(reply_markup=await get_service_category_keyboard(category))
    await callback.answer()


@work_tracking_router.callback_query(F.data.startswith("service:"))
async def handle_service_select(callback: types.CallbackQuery, state: FSMContext):
    """Выбор услуги — запись работы в БД"""
    service_code = callback.data.split(":")[1]
    service_name = get_name_preparation_work(service_code)

    data = await state.get_data()
    vin = data.get("current_vin")
    vehicle_id = data.get("current_vehicle_id")

    if not vin:
        await callback.answer("⚠️ VIN не определён", show_alert=True)
        return

    preparer_id = callback.from_user.id
    preparer_name = callback.from_user.first_name
    now = datetime.now()
    year = now.year
    month = now.month

    # 🔧 ИСПРАВЛЕНО: Явное закрытие сессии
    async with async_session() as session:
        try:
            repo = WorkRepository(session)
            work_cost = await repo.get_work_cost(f"service:{service_code}")
            price = work_cost.price if work_cost else 0

            await repo.add_work(
                preparer_id=preparer_id,
                preparer_name=preparer_name,
                vin=vin,
                vehicle_id=vehicle_id,
                service_code=f"service:{service_code}",
                service_name=service_name,
                price=price,
                year=year,
                month=month
            )

            await session.commit()
        except Exception as e:
            logger.error(f"Ошибка записи работы: {e}")
            await session.rollback()
            raise
        finally:
            await session.close()  # 🔧 Явное закрытие

    await callback.message.edit_caption(
        caption=f"{callback.message.caption}\n🔸{service_name}",
        reply_markup=await get_services_categories_keyboard()
    )
    await callback.answer(f"✅ Добавлено: {service_name}")


@work_tracking_router.callback_query(F.data == "finish_photozone")
async def handle_finish_photozone(callback: types.CallbackQuery, state: FSMContext):
    """Завершение фотозоны — запись работы фотографа + снятие статуса в MaxPoster"""

    # 🔧 1. Извлекаем VIN из caption
    text_caption = callback.message.caption or ""
    vin = None
    for line in text_caption.split('\n'):
        if '🔢 VIN:' in line:
            vin = line.split('🔢 VIN:')[1].strip()
            break

    # 🔧 2. Проверяем VIN СРАЗУ (до любых операций)
    if not vin:
        await callback.answer("⚠️ VIN не определён", show_alert=True)
        return

    # 🔧 3. Получаем vehicle_id из БД
    vehicle_id = None
    async with async_session() as session:
        from database.repositories.vehicle_repo import VehicleRepository
        repo = VehicleRepository(session)
        vehicle = await repo.get_vehicle_by_vin(vin)
        if vehicle:
            vehicle_id = vehicle.vehicle_id  # ID из MaxPoster API

    # 🔧 4. Снимаем статус в MaxPoster (если есть vehicle_id)
    status_text = ""
    if vehicle_id:
        from services.maxposter_api import MaxPosterAPI
        from setting import MAXPOSTER_TOKEN

        api = MaxPosterAPI(auth_token=MAXPOSTER_TOKEN)
        try:
            success = await api.remove_vehicle_status(
                vehicle_id=vehicle_id,
                status_type="content_preparation",
                deletion_comment="Фотосессия завершена пользователем через бота"
            )
            status_text = "✅ Статус снят в MaxPoster\n" if success else "⚠️ Не удалось снять статус в MaxPoster\n"
        finally:
            await api.close()  # 🔧 Закрываем сессию API
    else:
        status_text = "⚠️ vehicle_id не найден в БД\n"
    user = await get_info_user_to_db(callback.from_user.id)
    # 🔧 5. Записываем работу фотографа в БД
    photographer_id = callback.from_user.id
    photographer_name = f"{user.last_name} {user.first_name}"
    now = datetime.now()
    year = now.year
    month = now.month

    async with async_session() as session:
        try:
            from database.repositories.work_repo import WorkRepository
            repo = WorkRepository(session)
            await repo.add_photo_work(
                photographer_id=photographer_id,
                photographer_name=photographer_name,
                vin=vin,
                vehicle_id=vehicle_id,
                year=year,
                month=month
            )
            await session.commit()
        except Exception as e:
            logger.error(f"❌ Ошибка записи работы фотографа: {e}")
            await session.rollback()

    # 🔧 6. Обновляем интерфейс
    try:
        dt = await get_datetime()
        await callback.message.edit_caption(
            caption=f"{callback.message.caption}\n"
                    f"{dt}\n"
                    f"📸 Автомобиль вернулся из Фотозоны\n"
                    f"{status_text}",
            parse_mode=ParseMode.HTML
        )

        await callback.message.copy_to(
            chat_id=AWAIT_PREPARATION,  # или TEST_CHANEL — проверь константу
            reply_markup=await menu_preparation_task()
        )
        await callback.message.delete()

    except Exception as e:
        logger.error(f"❌ Ошибка обновления интерфейса: {e}")

    await callback.answer("📸 Фотосессия завершена!", show_alert=True)



@work_tracking_router.callback_query(F.data.in_(["respond", "does_not_match", "unreadable"]))
async def handle_engine_check(callback: types.CallbackQuery, state: FSMContext):
    """Сверка номера двигателя"""
    result_map = {
        "respond": "match",
        "does_not_match": "not_match",
        "unreadable": "unreadable"
    }
    result = result_map.get(callback.data, "unreadable")

    checker_id = callback.from_user.id
    checker_name = callback.from_user.first_name

    # 🔧 ИСПРАВЛЕНО: Явное закрытие сессии
    async with async_session() as session:
        try:
            repo = WorkRepository(session)
            await repo.add_engine_check(
                checker_id=checker_id,
                checker_name=checker_name,
                result=result
            )
            await session.commit()
        except Exception as e:
            logger.error(f"Ошибка сверки двигателя: {e}")
            await session.rollback()
            raise
        finally:
            await session.close()  # 🔧 Явное закрытие

    result_text = {
        "match": "✅ Номер Двигателя Соответствует",
        "not_match": "❌ Номер Двигателя Не Соответствует",
        "unreadable": "⚠️ Номер Двигателя Не Читаемый"
    }

    await callback.message.edit_caption(
        caption=f"{callback.message.caption}\n\n<b>{result_text.get(result, 'Нет результата')}</b>",
        parse_mode=ParseMode.HTML,
        reply_markup=None
    )

    await callback.answer(f"✅ Сверка записана: {result_text.get(result, '')}")


@work_tracking_router.callback_query(F.data == "work_reports")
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


@work_tracking_router.callback_query(F.data == "report_preparers")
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


@work_tracking_router.callback_query(F.data == "report_photographers")
async def handle_photographers_report(callback: types.CallbackQuery, state: FSMContext):
    """Отчёт по фотографам"""
    data = await state.get_data()
    year = data.get("report_year", datetime.now().year)
    month = data.get("report_month", datetime.now().month)

    # 🔧 ИСПРАВЛЕНО: Явное закрытие сессии
    async with async_session() as session:
        try:
            repo = WorkRepository(session)
            summary = await repo.get_all_photographers_summary(year, month)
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


@work_tracking_router.callback_query(F.data == "report_preparers_list")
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


@work_tracking_router.callback_query(F.data.startswith("report_preparer_detail:"))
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


@work_tracking_router.callback_query(F.data.startswith("report_preparer_vin:"))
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

# handlers/work_tracking.py

@work_tracking_router.callback_query(F.data == "report_current")
async def handle_report_current(callback: types.CallbackQuery, state: FSMContext):
    """Возврат к текущему месяцу"""
    now = datetime.now()
    await state.update_data(report_year=now.year, report_month=now.month)
    await callback.answer(f"📅 Отчёт за: {now.month}.{now.year}г.", show_alert=True)


@work_tracking_router.callback_query(F.data.startswith("report_month:"))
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


# handlers/work_tracking.py

@work_tracking_router.callback_query(F.data.startswith("get_full_report:"))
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