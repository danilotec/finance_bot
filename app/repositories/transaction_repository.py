from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.transaction import Transaction, TransactionType
from app.models.category import Category
from app.schemas.schemas import TransactionCreate


class TransactionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, user_id: int, data: TransactionCreate) -> Transaction:
        tx = Transaction(
            user_id=user_id,
            category_id=data.category_id,
            type=data.type,
            amount=float(data.amount),
            description=data.description,
            created_at=data.created_at,
        )
        if data.created_at:
            tx.created_at = data.created_at
        self._session.add(tx)
        await self._session.flush()
        await self._session.refresh(tx, ["category"])
        return tx

    async def list_by_user(
        self,
        user_id: int,
        limit: int = 10,
        offset: int = 0,
        category_id: int | None = None,
        tx_type: TransactionType | None = None,
    ) -> tuple[list[Transaction], int]:
        query = (
            select(Transaction)
            .options(selectinload(Transaction.category))
            .where(Transaction.user_id == user_id)
        )
        if category_id:
            query = query.where(Transaction.category_id == category_id)
        if tx_type:
            query = query.where(Transaction.type == tx_type)

        count_query = select(func.count()).select_from(query.subquery())
        total = (await self._session.execute(count_query)).scalar_one()

        query = query.order_by(Transaction.created_at.desc()).limit(limit).offset(offset)
        result = await self._session.execute(query)
        return list(result.scalars().all()), total

    async def monthly_summary(
        self, user_id: int, year: int, month: int
    ) -> dict:
        income_q = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == TransactionType.INCOME,
            func.strftime("%Y", Transaction.created_at) == str(year),
            func.strftime("%m", Transaction.created_at) == f"{month:02d}",
        )
        expense_q = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == TransactionType.EXPENSE,
            func.strftime("%Y", Transaction.created_at) == str(year),
            func.strftime("%m", Transaction.created_at) == f"{month:02d}",
        )
        total_income = Decimal(str((await self._session.execute(income_q)).scalar_one()))
        total_expense = Decimal(str((await self._session.execute(expense_q)).scalar_one()))
        return {
            "total_income": total_income,
            "total_expense": total_expense,
            "balance": total_income - total_expense,
        }

    async def period_summary(
        self, user_id: int, from_date: datetime, to_date: datetime
    ) -> dict:
        base = (
            select(
                Transaction.type,
                func.coalesce(func.sum(Transaction.amount), 0).label("total"),
                Category.name.label("category_name"),
                func.count(Transaction.id).label("count"),
            )
            .outerjoin(Category, Transaction.category_id == Category.id)
            .where(
                Transaction.user_id == user_id,
                Transaction.created_at >= from_date,
                Transaction.created_at <= to_date,
            )
            .group_by(Transaction.type, Category.name)
        )
        result = await self._session.execute(base)
        rows = result.all()

        total_income = Decimal("0")
        total_expense = Decimal("0")
        by_category: dict[str, dict] = {}

        for row in rows:
            amount = Decimal(str(row.total))
            cat_name = row.category_name or "Sem categoria"
            if row.type == TransactionType.INCOME:
                total_income += amount
            else:
                total_expense += amount
            key = f"{row.type.value}:{cat_name}"
            by_category[key] = {
                "category_name": cat_name,
                "total": amount,
                "count": row.count,
                "type": row.type,
            }

        return {
            "total_income": total_income,
            "total_expense": total_expense,
            "balance": total_income - total_expense,
            "by_category": list(by_category.values()),
        }

    async def list_for_export(self, user_id: int) -> list[Transaction]:
        result = await self._session.execute(
            select(Transaction)
            .options(selectinload(Transaction.category))
            .where(Transaction.user_id == user_id)
            .order_by(Transaction.created_at.desc())
        )
        return list(result.scalars().all())
