# database.py
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncAttrs
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column, Integer, String, BigInteger, Date


# --- Движок и сессия ---
engine = create_async_engine("sqlite+aiosqlite:///core/db.db")
async_session = async_sessionmaker(engine, expire_on_commit=False)


# --- Базовый класс ---
class Base(AsyncAttrs, DeclarativeBase):
    pass


# --- Таблица админов ---
class Admin(Base):
    __tablename__ = 'admins'

    id = Column(Integer, primary_key=True, autoincrement=True)
    admin_id = Column(BigInteger, unique=True, nullable=False)  # Уникальный ID телеграм


# --- Таблица пользователей ---
class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, unique=True, index=True, nullable=False)
    user_nickname = Column(String, nullable=False)
    user_fullname = Column(String, nullable=False)

# --- Таблица автомобилей на складе ---
class Warehouse(Base):
    __tablename__ = 'warehouse'
    id = Column(Integer, primary_key=True, autoincrement=True)
    march = Column(String, nullable=False)
    model = Column(String, nullable=False)
    vin = Column(String, nullable=False)
    mileage = Column(String, nullable=False)
    photo = Column(String, nullable=True)
    tusk_preparation = Column(String, nullable=True)


# --- Таблица автомобилей на осмотре ---
class Carinspection(Base):
    __tablename__ = 'car_inspection'
    id = Column(Integer, primary_key=True, autoincrement=True)
    march = Column(String, nullable=False)
    model = Column(String, nullable=False)
    vin = Column(String, nullable=False)
    mileage = Column(String, nullable=False)
    photo = Column(String, nullable=True)


# --- Инициализация БД ---
async def init_db():
    """Создаёт все таблицы в БД"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)