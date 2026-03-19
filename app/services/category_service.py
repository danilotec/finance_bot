from functools import lru_cache

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logger import get_logger
from app.models.category import Category
from app.repositories.category_repository import CategoryRepository
from app.schemas.schemas import CategoryCreate, CategoryOut

logger = get_logger(__name__)

# Simple in-memory cache: user_id -> list of CategoryOut
_category_cache: dict[int, list[CategoryOut]] = {}


def invalidate_cache(user_id: int) -> None:
    _category_cache.pop(user_id, None)


class CategoryService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = CategoryRepository(session)

    async def list_categories(self, user_id: int) -> list[CategoryOut]:
        if user_id in _category_cache:
            return _category_cache[user_id]

        categories = await self._repo.list_by_user(user_id)
        result = [CategoryOut.model_validate(c) for c in categories]
        _category_cache[user_id] = result
        return result

    async def create_category(self, user_id: int, name: str) -> CategoryOut | None:
        data = CategoryCreate(name=name)
        existing = await self._repo.get_by_name(data.name, user_id)
        if existing:
            logger.warning(f"Duplicate category | user_id={user_id} | name={data.name}")
            return None

        category = await self._repo.create(user_id, data)
        invalidate_cache(user_id)
        logger.info(f"Category created | user_id={user_id} | name={category.name}")
        return CategoryOut.model_validate(category)

    async def get_category(self, category_id: int, user_id: int) -> Category | None:
        return await self._repo.get_by_id(category_id, user_id)
