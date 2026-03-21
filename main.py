import asyncio
from aiogram import Bot, Dispatcher
from core.database import init_db
from setting import TOKEN

# Инициализация бота
bot = Bot(token=TOKEN)
dp = Dispatcher()


async def main():
    await init_db()
    print("База данных подключена, Бот запущен и готов к работе!")


    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("🛑 Бот остановлен")