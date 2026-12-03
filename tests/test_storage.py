from datetime import date

from fincli.models import TransactionType
from fincli.storage import TransactionFilter


def test_add_assigns_id_and_get_returns_it(repo, make_tx):
    saved = repo.add(make_tx(amount=4590, description="almoço"))
    assert saved.id == 1
    assert repo.get(saved.id) == saved


def test_get_missing_returns_none(repo):
    assert repo.get(999) is None


def test_list_is_ordered_newest_first(repo, make_tx):
    repo.add(make_tx(day=date(2026, 11, 1)))
    repo.add(make_tx(day=date(2026, 12, 5)))
    repo.add(make_tx(day=date(2026, 12, 1)))
    dates = [tx.occurred_on for tx in repo.list()]
    assert dates == [date(2026, 12, 5), date(2026, 12, 1), date(2026, 11, 1)]


def test_filters(repo, make_tx):
    repo.add(make_tx(category="mercado", day=date(2026, 11, 20)))
    repo.add(make_tx(category="mercado", day=date(2026, 12, 2)))
    repo.add(make_tx(category="lazer", day=date(2026, 12, 3)))
    repo.add(make_tx(amount=300000, category="salario", kind=TransactionType.INCOME,
                     day=date(2026, 12, 5)))

    assert len(repo.list(TransactionFilter(category="MERCADO"))) == 2
    assert len(repo.list(TransactionFilter(kind=TransactionType.INCOME))) == 1
    assert len(repo.list(TransactionFilter(date_from=date(2026, 12, 1)))) == 3
    assert len(repo.list(TransactionFilter(date_to=date(2026, 11, 30)))) == 1
    combined = TransactionFilter(
        category="mercado", date_from=date(2026, 12, 1), date_to=date(2026, 12, 31)
    )
    assert len(repo.list(combined)) == 1


def test_limit(repo, make_tx):
    for _ in range(5):
        repo.add(make_tx())
    assert len(repo.list(TransactionFilter(limit=2))) == 2


def test_delete(repo, make_tx):
    saved = repo.add(make_tx())
    assert repo.delete(saved.id) is True
    assert repo.delete(saved.id) is False
    assert repo.list() == []


def test_sql_injection_attempt_is_treated_as_plain_text(repo, make_tx):
    repo.add(make_tx(category="mercado"))
    assert repo.list(TransactionFilter(category="x' OR '1'='1")) == []
