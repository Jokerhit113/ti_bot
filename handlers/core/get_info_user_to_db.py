from database.repositories.admin_repo import AdminRepository
from database.session import async_session


async def get_info_user_to_db(user_id):
    async with async_session() as session:
        repo = AdminRepository(session)
        existing = await repo.get_user_by_id(user_id)
        return existing