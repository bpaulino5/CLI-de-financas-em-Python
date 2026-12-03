from fincli.models import TransactionType
from fincli.services import summarize


def test_summarize_totals_and_ranking(make_tx):
    txs = [
        make_tx(amount=100000, category="salario", kind=TransactionType.INCOME),
        make_tx(amount=3000, category="lazer"),
        make_tx(amount=12000, category="mercado"),
        make_tx(amount=8000, category="mercado"),
    ]
    summary = summarize(txs)
    assert summary.income_cents == 100000
    assert summary.expense_cents == 23000
    assert summary.balance_cents == 77000
    assert list(summary.expenses_by_category.items()) == [("mercado", 20000), ("lazer", 3000)]


def test_summarize_empty():
    summary = summarize([])
    assert summary.balance_cents == 0
    assert summary.expenses_by_category == {}
