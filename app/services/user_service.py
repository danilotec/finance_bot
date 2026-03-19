from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logger import get_logger
from app.models.user import User
from app.models.category import DEFAULT_CATEGORIES
from app.repositories.user_repository import UserRepository
from app.repositories.category_repository import CategoryRepository
from app.schemas.schemas import UserCreate

logger = get_logger(__name__)


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._user_repo = UserRepository(session)
        self._category_repo = CategoryRepository(session)

    async def get_or_create_user(
        self,
        telegram_id: int,
        username: str | None = None,
        first_name: str | None = None,
    ) -> User:
        data = UserCreate(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
        )
        user, created = await self._user_repo.get_or_create(data)

        if created:
            await self._category_repo.bulk_create_defaults(user.id, DEFAULT_CATEGORIES)
            logger.info(
                f"New user created | telegram_id={telegram_id} | "
                f"default_categories={len(DEFAULT_CATEGORIES)}"
            )
        return user
