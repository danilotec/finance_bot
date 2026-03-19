import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import DEFAULT_CATEGORIES
from app.services.user_service import UserService
from app.services.category_service import CategoryService, invalidate_cache


class TestUserService:
    async def test_creates_user_with_default_categories(self, db_session: AsyncSession):
        service = UserService(db_session)
        user = await service.get_or_create_user(
            telegram_id=111111, username="alice", first_name="Alice"
        )
        await db_session.commit()

        assert user.id is not None
        assert user.telegram_id == 111111

        cat_service = CategoryService(db_session)
        categories = await cat_service.list_categories(user.id)
        assert len(categories) == len(DEFAULT_CATEGORIES)

    async def test_get_existing_user_does_not_duplicate(self, db_session: AsyncSession):
        service = UserService(db_session)

        user1 = await service.get_or_create_user(telegram_id=222222)
        await db_session.commit()
        user2 = await service.get_or_create_user(telegram_id=222222)
        await db_session.commit()

        assert user1.id == user2.id

    async def test_user_has_correct_telegram_id(self, db_session: AsyncSession):
        service = UserService(db_session)
        user = await service.get_or_create_user(
            telegram_id=333333, username="bob", first_name="Bob"
        )
        await db_session.commit()

        assert user.telegram_id == 333333
        assert user.username == "bob"
        assert user.first_name == "Bob"


class TestCategoryService:
    async def test_create_category(self, db_session: AsyncSession, sample_user):
        invalidate_cache(sample_user.id)
        service = CategoryService(db_session)
        cat = await service.create_category(sample_user.id, "Viagens")
        await db_session.commit()

        assert cat is not None
        assert cat.name == "Viagens"
        assert cat.is_default is False

    async def test_create_duplicate_returns_none(self, db_session: AsyncSession, sample_user):
        invalidate_cache(sample_user.id)
        service = CategoryService(db_session)
        await service.create_category(sample_user.id, "Viagens")
        await db_session.commit()

        invalidate_cache(sample_user.id)
        duplicate = await service.create_category(sample_user.id, "Viagens")
        assert duplicate is None

    async def test_list_categories_cached(self, db_session: AsyncSession, sample_user):
        invalidate_cache(sample_user.id)
        service = CategoryService(db_session)

        result1 = await service.list_categories(sample_user.id)
        result2 = await service.list_categories(sample_user.id)

        assert result1 is result2  # same object = from cache

    async def test_cache_invalidated_after_create(self, db_session: AsyncSession, sample_user):
        invalidate_cache(sample_user.id)
        service = CategoryService(db_session)

        before = await service.list_categories(sample_user.id)
        await service.create_category(sample_user.id, "Nova Cat")
        await db_session.commit()

        after = await service.list_categories(sample_user.id)
        assert len(after) == len(before) + 1

    async def test_name_is_titlecased(self, db_session: AsyncSession, sample_user):
        invalidate_cache(sample_user.id)
        service = CategoryService(db_session)
        cat = await service.create_category(sample_user.id, "minha categoria")
        await db_session.commit()

        assert cat.name == "Minha Categoria"
