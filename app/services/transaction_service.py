import csv
import io
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logger import get_logger
from app.core.utils import utcnow
from app.models.transaction import TransactionType
from app.repositories.transaction_repository import TransactionRepository
from app.schemas.schemas import (
    TransactionCreate,
    TransactionOut,
    MonthlySummary,
    PeriodSummary,
    CategorySummary,
)

logger = get_logger(__name__)

PAGE_SIZE = 5


class TransactionService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = TransactionRepository(session)

    async def add_transaction(
        self,
        user_id: int,
        tx_type: TransactionType,
        amount: Decimal,
        category_id: int | None,
        description: str | None,
    ) -> TransactionOut:
        data = TransactionCreate(
            type=tx_type,
            amount=amount,
            category_id=category_id,
            description=description,
            created_at=utcnow(),
        )
        tx = await self._repo.create(user_id, data)
        logger.info(
            f"Transaction created | user_id={user_id} | type={tx_type} | "
            f"amount={amount} | category_id={category_id}"
        )
        out = TransactionOut(
            id=tx.id,
            type=tx.type,
            amount=Decimal(str(tx.amount)),
            description=tx.description,
            created_at=tx.created_at,
            category_name=tx.category.name if tx.category else None,
        )
        return out

    async def list_transactions(
        self,
        user_id: int,
        page: int = 1,
        category_id: int | None = None,
        tx_type: TransactionType | None = None,
    ) -> tuple[list[TransactionOut], int, int]:
        offset = (page - 1) * PAGE_SIZE
        txs, total = await self._repo.list_by_user(
            user_id=user_id,
            limit=PAGE_SIZE,
            offset=offset,
            category_id=category_id,
            tx_type=tx_type,
        )
        total_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        result = [
            TransactionOut(
                id=tx.id,
                type=tx.type,
                amount=Decimal(str(tx.amount)),
                description=tx.description,
                created_at=tx.created_at,
                category_name=tx.category.name if tx.category else None,
            )
            for tx in txs
        ]
        return result, total_pages, total

    async def monthly_summary(self, user_id: int, year: int, month: int) -> MonthlySummary:
        data = await self._repo.monthly_summary(user_id, year, month)
        return MonthlySummary(
            year=year,
            month=month,
            total_income=data["total_income"],
            total_expense=data["total_expense"],
            balance=data["balance"],
        )

    async def period_summary(
        self, user_id: int, from_date: datetime, to_date: datetime
    ) -> PeriodSummary:
        data = await self._repo.period_summary(user_id, from_date, to_date)
        by_category = [
            CategorySummary(
                category_name=row["category_name"],
                total=row["total"],
                count=row["count"],
            )
            for row in data["by_category"]
        ]
        return PeriodSummary(
            from_date=from_date,
            to_date=to_date,
            total_income=data["total_income"],
            total_expense=data["total_expense"],
            balance=data["balance"],
            by_category=by_category,
        )

    async def export_csv(self, user_id: int) -> str:
        txs = await self._repo.list_for_export(user_id)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["ID", "Tipo", "Valor", "Categoria", "Descrição", "Data"])
        for tx in txs:
            writer.writerow([
                tx.id,
                "Receita" if tx.type == TransactionType.INCOME else "Despesa",
                f"{float(tx.amount):.2f}",
                tx.category.name if tx.category else "",
                tx.description or "",
                tx.created_at.strftime("%d/%m/%Y %H:%M"),
            ])
        return output.getvalue()
