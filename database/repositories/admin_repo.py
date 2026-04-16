# database/repositories/admin_repo.py
import logging
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from database.models import AdminUser

logger = logging.getLogger(__name__)


class AdminRepository:
    """Репозиторий для управления пользователями бота"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_user_by_id(self, user_id: int) -> Optional[AdminUser]:
        """Получить пользователя по Telegram ID"""
        stmt = select(AdminUser).where(AdminUser.user_id == user_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_by_username(self, username: str) -> Optional[AdminUser]:
        """Получить пользователя по @username"""
        stmt = select(AdminUser).where(AdminUser.username == username.lstrip('@'))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all_users(self, active_only: bool = False) -> List[AdminUser]:
        """Получить всех пользователей"""
        stmt = select(AdminUser)
        if active_only:
            stmt = stmt.where(AdminUser.is_active == True)
        stmt = stmt.order_by(AdminUser.created_at.desc())
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def create_user(
            self,
            user_id: int,
            username: str,
            first_name: str,
            last_name: Optional[str] = None,
            position: str = "Сотрудник",
            is_main_admin: bool = False
    ) -> AdminUser:
        """Создать нового пользователя"""
        user = AdminUser(
            user_id=user_id,
            username=username.lstrip('@') if username else None,
            first_name=first_name,
            last_name=last_name,
            position=position,
            is_active=True,
            is_main_admin=is_main_admin
        )
        self.session.add(user)
        logger.info(f"➕ Создан пользователь: {username} ({position})")
        return user

    async def update_user(
            self,
            user_id: int,
            username: Optional[str] = None,
            first_name: Optional[str] = None,
            last_name: Optional[str] = None,
            position: Optional[str] = None,
            is_active: Optional[bool] = None
    ) -> bool:
        """Обновить данные пользователя"""
        stmt = update(AdminUser).where(AdminUser.user_id == user_id)

        updates = {}
        if username is not None:
            updates['username'] = username.lstrip('@')
        if first_name is not None:
            updates['first_name'] = first_name
        if last_name is not None:
            updates['last_name'] = last_name
        if position is not None:
            updates['position'] = position
        if is_active is not None:
            updates['is_active'] = is_active

        if not updates:
            return False

        stmt = stmt.values(**updates)
        result = await self.session.execute(stmt)
        return result.rowcount > 0

    async def delete_user(self, user_id: int) -> bool:
        """Удалить пользователя"""
        stmt = delete(AdminUser).where(AdminUser.user_id == user_id)
        result = await self.session.execute(stmt)
        logger.info(f"🗑️ Удалён пользователь ID: {user_id}")
        return result.rowcount > 0

    async def is_admin(self, user_id: int) -> bool:
        """Проверить, есть ли у пользователя доступ"""
        user = await self.get_user_by_id(user_id)
        return user is not None and user.is_active

    async def is_main_admin(self, user_id: int) -> bool:
        """Проверить, является ли пользователь главным админом"""
        user = await self.get_user_by_id(user_id)
        return user is not None and user.is_main_admin and user.is_active