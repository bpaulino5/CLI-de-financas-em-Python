from datetime import date

import pytest

from fincli.models import (
    Transaction,
    TransactionType,
    ValidationError,
    parse_amount,
    parse_date,
    parse_month,
    parse_positive_int,
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [("45.90", 4590), ("45,90", 4590), ("10", 1000), (" 0,01 ", 1), ("1234.5", 123450)],
)
def test_parse_amount_valid(text, expected):
    assert parse_amount(text) == expected


@pytest.mark.parametrize("text", ["abc", "", "0", "-3", "0.004", "nan", "inf"])
def test_parse_amount_invalid(text):
    with pytest.raises(ValidationError):
        parse_amount(text)


def test_parse_date():
    assert parse_date("2026-12-01") == date(2026, 12, 1)
    with pytest.raises(ValidationError):
        parse_date("01/12/2026")


@pytest.mark.parametrize(
    ("text", "first", "last"),
    [
        ("2026-12", date(2026, 12, 1), date(2026, 12, 31)),
        ("2026-02", date(2026, 2, 1), date(2026, 2, 28)),
        ("2028-02", date(2028, 2, 1), date(2028, 2, 29)),
    ],
)
def test_parse_month(text, first, last):
    assert parse_month(text) == (first, last)


@pytest.mark.parametrize("text", ["2026", "2026-13", "abc-01", "2026-1-1"])
def test_parse_month_invalid(text):
    with pytest.raises(ValidationError):
        parse_month(text)


def test_parse_positive_int():
    assert parse_positive_int("5") == 5
    for bad in ("0", "-1", "x"):
        with pytest.raises(ValidationError):
            parse_positive_int(bad)


def test_transaction_normalizes_fields():
    tx = Transaction(500, "  Mercado ", TransactionType.EXPENSE, date(2026, 12, 1), " pão ")
    assert tx.category == "mercado"
    assert tx.description == "pão"


def test_transaction_rejects_invalid_data():
    with pytest.raises(ValidationError):
        Transaction(0, "x", TransactionType.EXPENSE, date(2026, 12, 1))
    with pytest.raises(ValidationError):
        Transaction(100, "   ", TransactionType.EXPENSE, date(2026, 12, 1))