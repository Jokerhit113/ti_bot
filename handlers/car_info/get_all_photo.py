# get_all_photo.py
import asyncio
import json
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InputMediaPhoto
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from sqlalchemy import select
from database.models import Vehicle
from database.session import async_session
from handlers.core.delete_message import back_to_main_menu
from keyboards.main_menu_inline import get_vehicle_details_keyboard

get_all_photo_router = Router()
PHOTOS_PER_ALBUM = 10  # Максимум 10 фото в альбоме Telegram


@get_all_photo_router.callback_query(F.data == "get_all_photo")
async def handle_view_all_photos(callback: CallbackQuery, state: FSMContext):
    """
    Отправить все фотографии автомобиля пользователю альбомами по 10 фото
    """
    # Извлекаем VIN из подписи сообщения
    text_caption = callback.message.caption
    vin = None
    for line in text_caption.split('\n'):
        if '🔢 VIN:' in line:
            vin = line.split('🔢 VIN:')[1].strip()
            break

    if not vin:
        await callback.answer("❌ Не удалось определить VIN", show_alert=True)
        return

    await callback.answer("📸 Загружаю фотографии...")

    # Получаем автомобиль из БД
    async with async_session() as session:
        stmt = select(Vehicle).where(Vehicle.vin == vin)
        result = await session.execute(stmt)
        vehicle = result.scalar_one_or_none()

    if not vehicle:
        await callback.message.answer(
            "❌ <b>Автомобиль не найден</b>",
            parse_mode="HTML",
            reply_markup=await get_vehicle_details_keyboard()
        )
        return

    # 🔧 Парсим фото из JSON (массив объектов)
    photos_urls = []
    if vehicle.photos:
        try:
            photos_data = json.loads(vehicle.photos)

            if isinstance(photos_data, list):
                # Сортируем по sortOrder и извлекаем URL
                sorted_photos = sorted(
                    photos_data,
                    key=lambda x: x.get('sortOrder', 0)
                )
                photos_urls = [
                    photo.get('url')
                    for photo in sorted_photos
                    if photo.get('url')
                ]
            else:
                photos_urls = [photos_data] if isinstance(photos_data, str) else []

        except json.JSONDecodeError as e:
            await callback.message.answer(
                f"❌ <b>Ошибка парсинга фото:</b> {e}",
                parse_mode="HTML"
            )
            return

    if not photos_urls:
        await callback.message.answer(
            "📷 <b>Нет фотографий</b>\n\n"
            "К сожалению, для этого автомобиля нет загруженных фото.",
            reply_markup=await get_vehicle_details_keyboard(),
            parse_mode="HTML"
        )
        return

    # 📦 Отправляем фото альбомами по 10 штук
    total_photos = len(photos_urls)
    total_albums = (total_photos + PHOTOS_PER_ALBUM - 1) // PHOTOS_PER_ALBUM

    # Сообщение о начале отправки
    await callback.message.answer(
        f"📸 <b>Отправляю фотографии</b>\n\n"
        f"🚗 {vehicle.brand} {vehicle.model} ({vehicle.year})\n"
        f"🔢 VIN: <code>{vehicle.vin}</code>\n\n"
        f"📊 Всего фото: {total_photos}\n"
        f"📦 Альбомов: {total_albums}\n\n"
        f"<i>Ожидайте...</i>",
        parse_mode="HTML"
    )

    # Отправляем альбомы
    for album_num in range(total_albums):
        start = album_num * PHOTOS_PER_ALBUM
        end = start + PHOTOS_PER_ALBUM
        batch = photos_urls[start:end]

        # Формируем медиа-группу для альбома
        media_group = []

        # Подпись только для первого фото в альбоме
        album_caption = (
            f"📸 <b>Фото {start + 1}-{min(end, total_photos)} из {total_photos}</b>\n"
            f"🚗 {vehicle.brand} {vehicle.model}\n"
            f"🔢 VIN: <code>{vehicle.vin[-4:]}</code>"
        )

        for i, photo_url in enumerate(batch):
            media_group.append(
                InputMediaPhoto(
                    media=photo_url,
                    # Caption только на первом фото в альбоме
                    caption=album_caption if i == 0 else None,
                    parse_mode="HTML"
                )
            )

        # Отправляем альбом
        try:
            await callback.bot.send_media_group(
                chat_id=callback.message.chat.id,
                media=media_group
            )
        except Exception as e:
            await callback.message.answer(
                f"⚠️ Ошибка отправки альбома #{album_num + 1}: {e}",
                parse_mode="HTML"
            )

        # Небольшая пауза между альбомами (чтобы не спамить)
        if album_num < total_albums - 1:
            await asyncio.sleep(0.5)

    # Сообщение о завершении
    await callback.message.answer(
        f"✅ <b>Готово!</b>\n\n"
        f"Отправлено {total_photos} фотографий в {total_albums} альбомах.",
        parse_mode="HTML",
        reply_markup=await back_to_main_menu()
    )