from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.transaction import TransactionType
from app.repositories.transaction_repository import TransactionRepository
from app.schemas.schemas import TransactionCreate
from app.services.transaction_service import TransactionService
from app.core.utils import utcnow


class TestTransactionRepository:
    async def test_create_income(self, db_session: AsyncSession, sample_user, sample_category):
        repo = TransactionRepository(db_session)
        data = TransactionCreate(
            type=TransactionType.INCOME,
            amount=Decimal("1500.00"),
            category_id=sample_category.id,
            description="Salário",
            created_at=utcnow(),
        )
        tx = await repo.create(sample_user.id, data)
        await db_session.commit()

        assert tx.id is not None
        assert tx.type == TransactionType.INCOME
        assert float(tx.amount) == pytest.approx(1500.00)
        assert tx.description == "Salário"

    async def test_create_expense(self, db_session: AsyncSession, sample_user, sample_category):
        repo = TransactionRepository(db_session)
        data = TransactionCreate(
            type=TransactionType.EXPENSE,
            amount=Decimal("45.50"),
            category_id=sample_category.id,
            description="Almoço",
            created_at=utcnow(),
        )
        tx = await repo.create(sample_user.id, data)
        await db_session.commit()

        assert tx.type == TransactionType.EXPENSE
        assert float(tx.amount) == pytest.approx(45.50)

    async def test_list_by_user_pagination(self, db_session: AsyncSession, sample_user, sample_category):
        repo = TransactionRepository(db_session)
        for i in range(12):
            await repo.create(
                sample_user.id,
                TransactionCreate(
                    type=TransactionType.EXPENSE,
                    amount=Decimal("10.00"),
                    category_id=sample_category.id,
                    description=f"Tx {i}",
                    created_at=utcnow(),
                ),
            )
        await db_session.commit()

        page1, total = await repo.list_by_user(sample_user.id, limit=5, offset=0)
        page2, _ = await repo.list_by_user(sample_user.id, limit=5, offset=5)

        assert total == 12
        assert len(page1) == 5
        assert len(page2) == 5
        assert {tx.id for tx in page1}.isdisjoint({tx.id for tx in page2})

    async def test_monthly_summary(self, db_session: AsyncSession, sample_user, sample_category):
        repo = TransactionRepository(db_session)
        now = datetime.now(timezone.utc)

        await repo.create(
            sample_user.id,
            TransactionCreate(
                type=TransactionType.INCOME,
                amount=Decimal("3000.00"),
                category_id=sample_category.id,
                created_at=now,
            ),
        )
        await repo.create(
            sample_user.id,
            TransactionCreate(
                type=TransactionType.EXPENSE,
                amount=Decimal("800.00"),
                category_id=sample_category.id,
                created_at=now,
            ),
        )
        await db_session.commit()

        summary = await repo.monthly_summary(sample_user.id, now.year, now.month)

        assert summary["total_income"] == Decimal("3000.00")
        assert summary["total_expense"] == Decimal("800.00")
        assert summary["balance"] == Decimal("2200.00")


class TestTransactionService:
    async def test_add_income(self, db_session: AsyncSession, sample_user, sample_category):
        service = TransactionService(db_session)
        tx = await service.add_transaction(
            user_id=sample_user.id,
            tx_type=TransactionType.INCOME,
            amount=Decimal("2500.00"),
            category_id=sample_category.id,
            description="Freelance",
        )
        await db_session.commit()

        assert tx.type == TransactionType.INCOME
        assert tx.amount == Decimal("2500.00")
        assert tx.category_name == "Alimentação"

    async def test_list_returns_pages(self, db_session: AsyncSession, sample_user, sample_category):
        service = TransactionService(db_session)
        for _ in range(7):
            await service.add_transaction(
                user_id=sample_user.id,
                tx_type=TransactionType.EXPENSE,
                amount=Decimal("20.00"),
                category_id=sample_category.id,
                description="Item",
            )
        await db_session.commit()

        txs, total_pages, total = await service.list_transactions(sample_user.id, page=1)

        assert total == 7
        assert total_pages == 2
        assert len(txs) == 5

    async def test_export_csv_format(self, db_session: AsyncSession, sample_user, sample_category):
        service = TransactionService(db_session)
        await service.add_transaction(
            user_id=sample_user.id,
            tx_type=TransactionType.INCOME,
            amount=Decimal("500.00"),
            category_id=sample_category.id,
            description="Bônus",
        )
        await db_session.commit()

        csv = await service.export_csv(sample_user.id)

        assert "ID" in csv
        assert "Receita" in csv
        assert "500.00" in csv
        assert "Bônus" in csv
