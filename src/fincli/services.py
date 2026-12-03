"""Regras de negócio sobre listas de transações (funções puras, fáceis de testar)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from fincli.models import Transaction, TransactionType


@dataclass(frozen=True)
class Summary:
    income_cents: int
    expense_cents: int
    expenses_by_category: dict[str, int]

    @property
    def balance_cents(self) -> int:
        return self.income_cents - self.expense_cents


def summarize(transactions: Iterable[Transaction]) -> Summary:
    income = 0
    expense = 0
    by_category: dict[str, int] = defaultdict(int)

    for tx in transactions:
        if tx.kind is TransactionType.INCOME:
            income += tx.amount_cents
        else:
            expense += tx.amount_cents
            by_category[tx.category] += tx.amount_cents

    ranked = dict(sorted(by_category.items(), key=lambda item: item[1], reverse=True))
    return Summary(income_cents=income, expense_cents=expense, expenses_by_category=ranked)
