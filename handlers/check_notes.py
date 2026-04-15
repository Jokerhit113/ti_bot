import re

from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy import select

from database.models import Vehicle
from database.session import async_session

check_notes_router = Router()

@check_notes_router.callback_query(F.data == "check_notes")
async def check_notes(callback: CallbackQuery):
    text_caption = callback.message.caption
    vin = re.search(r'🔢 VIN:\s*([A-HJ-NPR-Z0-9]{17})', text_caption)
    if vin:
        vin = vin.group(1)
    else:
        await callback.answer(text="Vin Код не указан", show_alert=True)
        pass
    async with async_session() as session:
        stmt = select(Vehicle).where(Vehicle.vin == vin)
        result = await session.execute(stmt)
        vehicle = result.scalar_one_or_none()
        if not vehicle:
            await callback.answer(text="По этому Vin нет автомобилей на складе", show_alert=True)
        else:
            text = vehicle.notice
            await callback.message.answer(text=text)

    await callback.answer()

@check_notes_router.callback_query(F.data == "check_notes_repair")
async def check_notes_repair(callback: CallbackQuery):
    text_caption = callback.message.caption
    vin = re.search(r'🔢 VIN:\s*([A-HJ-NPR-Z0-9]{17})', text_caption)
    if vin:
        vin = vin.group(1)
    else:
        await callback.answer(text="Vin Код не указан", show_alert=True)
        pass
    async with async_session() as session:
        stmt = select(Vehicle).where(Vehicle.vin == vin)
        result = await session.execute(stmt)
        vehicle = result.scalar_one_or_none()
        if not vehicle:
            await callback.answer(text="По этому Vin нет автомобилей на складе", show_alert=True)
        else:
            text = vehicle.status_note
            await callback.message.answer(text=text)

    await callback.answer()