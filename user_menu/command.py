

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from handlers.admin import check_user_access

command_router = Router()

@command_router.message(Command("start"))
async def start_command(message: Message):
    # Проверка доступа
    if not await check_user_access(message.from_user.id):
        await message.answer("❌ У вас нет доступа к боту")
        return

    await message.answer(f"Привет {message.from_user.first_name}")