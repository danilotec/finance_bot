from decimal import Decimal

import pytest

from app.core.utils import parse_amount, format_currency


class TestParseAmount:
    def test_dot_decimal(self):
        assert parse_amount("150.50") == Decimal("150.50")

    def test_comma_decimal(self):
        assert parse_amount("150,50") == Decimal("150.50")

    def test_integer_string(self):
        assert parse_amount("1500") == Decimal("1500")

    def test_invalid_text(self):
        assert parse_amount("abc") is None

    def test_zero_returns_none(self):
        assert parse_amount("0") is None

    def test_negative_returns_none(self):
        assert parse_amount("-10") is None

    def test_whitespace_stripped(self):
        assert parse_amount("  200,00  ") == Decimal("200.00")


class TestFormatCurrency:
    def test_integer(self):
        assert format_currency(1500) == "R$ 1.500,00"

    def test_decimal(self):
        assert format_currency(Decimal("45.50")) == "R$ 45,50"

    def test_large_value(self):
        result = format_currency(1000000)
        assert "1.000.000" in result
