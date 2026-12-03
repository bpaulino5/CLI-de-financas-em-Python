from datetime import date

import pytest

from fincli.config import Settings
from fincli.models import Transaction, TransactionType
from fincli.storage import TransactionRepository

DEFAULT_DAY = date(2026, 12, 1)


@pytest.fixture
def settings(tmp_path):
    return Settings(db_path=tmp_path / "test.db", currency="R$", default_category="outros")


@pytest.fixture
def repo(settings):
    return TransactionRepository(settings.db_path)


@pytest.fixture
def make_tx():
    def factory(amount=1000, category="mercado", kind=TransactionType.EXPENSE,
                day=DEFAULT_DAY, description=""):
        return Transaction(
            amount_cents=amount,
            category=category,
            kind=kind,
            occurred_on=day,
            description=description,
        )

    return factory
