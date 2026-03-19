from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.schemas import UserCreate


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_telegram_id(self, telegram_id: int) -> User | None:
        result = await self._session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none()

    async def create(self, data: UserCreate) -> User:
        user = User(
            telegram_id=data.telegram_id,
            username=data.username,
            first_name=data.first_name,
        )
        self._session.add(user)
        await self._session.flush()
        await self._session.refresh(user)
        return user

    async def get_or_create(self, data: UserCreate) -> tuple[User, bool]:
        user = await self.get_by_telegram_id(data.telegram_id)
        if user:
            return user, False
        user = await self.create(data)
        return user, True
