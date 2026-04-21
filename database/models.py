# database/models.py
from sqlalchemy import Integer, String, DateTime, Boolean, ForeignKey, Text, UniqueConstraint, BigInteger
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from typing import Optional


class Base(DeclarativeBase):
    pass


class Vehicle(Base):
    """Модель автомобиля для БД"""
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # 🚗 Основные данные
    vin: Mapped[str] = mapped_column(String(17), index=True, unique=True)  # VIN — уникальный ключ
    brand: Mapped[str] = mapped_column(String(50), default="Не указано")
    model: Mapped[str] = mapped_column(String(50), default="Не указано")
    modification: Mapped[str] = mapped_column(String(50), default="Не указано")
    complectation: Mapped[str] = mapped_column(Text, default="Не указана")
    year: Mapped[int] = mapped_column(Integer, default=0)
    mileage: Mapped[int] = mapped_column(Integer, default=0)

    # 📋 Дополнительная информация
    source: Mapped[str] = mapped_column(String(100), default="Не указан")
    notice: Mapped[str] = mapped_column(Text, default="Заметки не прописаны")
    status: Mapped[str] = mapped_column(String(50), default="Не указан")
    status_note: Mapped[str] = mapped_column(Text, default="Задачи по проблеме не прописаны", nullable=False)
    contract_type: Mapped[str] = mapped_column(String(100), default="Не указан")

    # 📅 Даты и сроки
    acquisition_date: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    days_on_stock: Mapped[int] = mapped_column(Integer, default=0)

    # 💰 Продажа
    price: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_in_sale: Mapped[bool] = mapped_column(Boolean, default=False)
    autoteka: Mapped[str] = mapped_column(Text, default="Ещё не скачена")

    # 🏷️ Мета-данные
    tags: Mapped[str] = mapped_column(Text, default="")  # Храним как JSON-строку
    photos: Mapped[str] = mapped_column(Text, default="")  # Храним как JSON-строку
    first_photo: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # 🔧 Системные поля
    vehicle_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # ID из API



    # 🕐 Временные метки
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )
    synced_at: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )  # Время последней синхронизации

    __table_args__ = (
        UniqueConstraint('vin', name='uq_vehicles_vin'),
    )

    def __repr__(self):
        return f"<Vehicle {self.brand} {self.model} ({self.vin})>"


# database/models.py (добавь в конец файла)

class AdminUser(Base):
    """Модель пользователя с правами доступа к боту"""
    __tablename__ = "admin_users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # 🔑 Telegram данные
    user_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)  # Telegram ID
    username: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # @username
    first_name: Mapped[str] = mapped_column(String(100), default="")  # Имя
    last_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # Фамилия

    # 👔 Должность
    position: Mapped[str] = mapped_column(String(100), default="Сотрудник")

    # 🔐 Права доступа
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)  # Активен ли доступ
    is_main_admin: Mapped[bool] = mapped_column(Boolean, default=False)  # Главный админ

    # 🕐 Временные метки
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
                                                 onupdate=func.now())

    def __repr__(self):
        return f"<AdminUser {self.username} ({self.position})>"


# database/models.py (добавь в конец файла, после AdminUser)

class WorkCost(Base):
    """Таблица стоимости работ (редактируемая админом)"""
    __tablename__ = "work_costs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    service_code: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    service_name: Mapped[str] = mapped_column(String(100))
    price: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
                                                 onupdate=func.now())


class WorkCostPhotographer(Base):
    """Таблица стоимости работ фотографа (отдельная от подготовщиков)"""
    __tablename__ = "work_costs_photographer"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    service_code: Mapped[str] = mapped_column(String(50), unique=True, index=True)  # photo_service:wheels_blackening
    service_name: Mapped[str] = mapped_column(String(100))  # Чернение колёс
    price: Mapped[int] = mapped_column(Integer, default=0)  # Стоимость в рублях
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
                                                 onupdate=func.now())

    def __repr__(self):
        return f"<WorkCostPhotographer {self.service_name} — {self.price}₽>"


class MonthlyWork(Base):
    """Ежемесячная таблица выполненных работ подготовщиков"""
    __tablename__ = "monthly_works"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    year: Mapped[int] = mapped_column(Integer)
    month: Mapped[int] = mapped_column(Integer)
    preparer_id: Mapped[int] = mapped_column(BigInteger)
    preparer_name: Mapped[str] = mapped_column(String(100))
    vin: Mapped[str] = mapped_column(String(17))
    vehicle_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    service_code: Mapped[str] = mapped_column(String(50))
    service_name: Mapped[str] = mapped_column(String(100))
    price: Mapped[int] = mapped_column(Integer, default=0)
    completed_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint('preparer_id', 'vin', 'service_code', 'year', 'month', name='uq_monthly_work_unique'),
    )


# database/models.py (обнови класс MonthlyPhotographer)

class MonthlyPhotographer(Base):
    """Ежемесячная таблица работ фотографов"""
    __tablename__ = "monthly_photographers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # 📅 Период
    year: Mapped[int] = mapped_column(Integer)
    month: Mapped[int] = mapped_column(Integer)

    # 📸 Фотограф
    photographer_id: Mapped[int] = mapped_column(BigInteger)
    photographer_name: Mapped[str] = mapped_column(String(100))

    # 🚗 Автомобиль
    vin: Mapped[str] = mapped_column(String(17))
    vehicle_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # 🔧 Работа (🆕 Добавлено)
    service_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    service_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    price: Mapped[int] = mapped_column(Integer, default=0)

    # 🕐 Время
    photo_completed_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint('photographer_id', 'vin', 'service_code', 'year', 'month', name='uq_monthly_photo_unique'),
    )




class EngineCheckLog(Base):
    """Журнал сверок номера двигателя"""
    __tablename__ = "engine_check_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # 🚗 Автомобиль (опционально)
    vin: Mapped[Optional[str]] = mapped_column(String(17), nullable=True, index=True)  # ✅ Сделал nullable
    vehicle_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # 👤 Кто проверял
    checker_id: Mapped[int] = mapped_column(BigInteger)
    checker_name: Mapped[str] = mapped_column(String(100))

    # ✅ Результат
    result: Mapped[str] = mapped_column(String(20))  # "match", "not_match", "unreadable"

    # 🕐 Время
    checked_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())


