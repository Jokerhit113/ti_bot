import re

from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy import select

from database.models import Vehicle
from database.session import async_session

get_autoteka_router = Router()

@get_autoteka_router.callback_query(F.data == "get_autoteka")
async def get_autoteka(callback: CallbackQuery):
    text_caption = callback.message.caption
    for line in text_caption.split('\n'):
        if '🔢 VIN:' in line:
            vin = line.split('🔢 VIN:')[1].strip()
            break
    async with async_session() as session:
        stmt = select(Vehicle).where(Vehicle.vin == vin)
        result = await session.execute(stmt)
        vehicle = result.scalar_one_or_none()
        if not vehicle:
            await callback.answer(text="По этому Vin нет автомобилей на складе", show_alert=True)
        else:
            text = vehicle.autoteka

    await callback.message.answer(text=text)
    await callback.answer()