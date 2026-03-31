

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

command_router = Router()

@command_router.message(Command("start"))
async def start_command(message: Message):
    await message.answer(f"Привет {message.from_user.first_name}")

@command_router.message(Command("sync"))
async def sync_command(message: Message):
    await message.answer(f"<UNK> {message.from_user.first_name}")