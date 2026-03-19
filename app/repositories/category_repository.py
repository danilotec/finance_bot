from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category
from app.schemas.schemas import CategoryCreate


class CategoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_by_user(self, user_id: int) -> list[Category]:
        result = await self._session.execute(
            select(Category)
            .where(Category.user_id == user_id)
            .order_by(Category.is_default.desc(), Category.name)
        )
        return list(result.scalars().all())

    async def get_by_id(self, category_id: int, user_id: int) -> Category | None:
        result = await self._session.execute(
            select(Category).where(
                Category.id == category_id,
                Category.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_by_name(self, name: str, user_id: int) -> Category | None:
        result = await self._session.execute(
            select(Category).where(
                Category.name == name,
                Category.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def create(self, user_id: int, data: CategoryCreate, is_default: bool = False) -> Category:
        category = Category(user_id=user_id, name=data.name, is_default=is_default)
        self._session.add(category)
        await self._session.flush()
        await self._session.refresh(category)
        return category

    async def bulk_create_defaults(self, user_id: int, names: list[str]) -> list[Category]:
        categories = [
            Category(user_id=user_id, name=name, is_default=True)
            for name in names
        ]
        self._session.add_all(categories)
        await self._session.flush()
        return categories
