import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.db.session import Base
from app.models import User, Category, Transaction  # noqa: F401 – register models

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine(TEST_DATABASE_URL, future=True)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )

    async with session_factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture
async def sample_user(db_session: AsyncSession):
    from app.repositories.user_repository import UserRepository
    from app.schemas.schemas import UserCreate

    repo = UserRepository(db_session)
    user, _ = await repo.get_or_create(
        UserCreate(telegram_id=123456789, username="testuser", first_name="Test")
    )
    await db_session.commit()
    return user


@pytest_asyncio.fixture
async def sample_category(db_session: AsyncSession, sample_user):
    from app.repositories.category_repository import CategoryRepository
    from app.schemas.schemas import CategoryCreate

    repo = CategoryRepository(db_session)
    cat = await repo.create(
        sample_user.id, CategoryCreate(name="Alimentação"), is_default=True
    )
    await db_session.commit()
    return cat
