# handlers/__init__.py
from aiogram import Router
from . import stock

# Создаём главный роутер
router = Router()

# Включаем роутеры
router.include_router(stock.router)