from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def parse_amount(value: str) -> Decimal | None:
    """Parse a string to Decimal, supporting comma or dot as decimal separator."""
    try:
        normalized = value.strip().replace(",", ".")
        amount = Decimal(normalized)
        if amount <= 0:
            return None
        return amount
    except InvalidOperation:
        return None


def format_currency(value: Decimal | float) -> str:
    return f"R$ {float(value):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def format_date(dt: datetime) -> str:
    return dt.strftime("%d/%m/%Y %H:%M")
