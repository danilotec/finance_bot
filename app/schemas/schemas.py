from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field, field_validator

from app.models.transaction import TransactionType


# ── User ──────────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    telegram_id: int
    username: Optional[str] = None
    first_name: Optional[str] = None


class UserOut(BaseModel):
    id: int
    telegram_id: int
    username: Optional[str] = None
    first_name: Optional[str] = None

    model_config = {"from_attributes": True}


# ── Category ──────────────────────────────────────────────────────────────────

class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        return v.strip().title()


class CategoryOut(BaseModel):
    id: int
    name: str
    is_default: bool

    model_config = {"from_attributes": True}


# ── Transaction ───────────────────────────────────────────────────────────────

class TransactionCreate(BaseModel):
    type: TransactionType
    amount: Decimal = Field(..., gt=0, decimal_places=2)
    category_id: Optional[int] = None
    description: Optional[str] = Field(default=None, max_length=255)
    created_at: Optional[datetime] = None


class TransactionOut(BaseModel):
    id: int
    type: TransactionType
    amount: Decimal
    description: Optional[str]
    created_at: datetime
    category_name: Optional[str] = None

    model_config = {"from_attributes": True}


# ── Summary ───────────────────────────────────────────────────────────────────

class MonthlySummary(BaseModel):
    year: int
    month: int
    total_income: Decimal
    total_expense: Decimal
    balance: Decimal


class CategorySummary(BaseModel):
    category_name: str
    total: Decimal
    count: int


class PeriodSummary(BaseModel):
    from_date: datetime
    to_date: datetime
    total_income: Decimal
    total_expense: Decimal
    balance: Decimal
    by_category: list[CategorySummary]
