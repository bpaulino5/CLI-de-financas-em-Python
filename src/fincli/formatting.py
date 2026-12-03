"""Formatação de saída para o terminal (sem dependências externas)."""

from __future__ import annotations

from collections.abc import Sequence

from fincli.models import Transaction, TransactionType
from fincli.services import Summary


def format_money(cents: int, currency: str = "R$") -> str:
    """4590 -> 'R$ 45,90'; 123456789 -> 'R$ 1.234.567,89'."""
    sign = "-" if cents < 0 else ""
    reais, centavos = divmod(abs(cents), 100)
    reais_text = f"{reais:,}".replace(",", ".")
    return f"{sign}{currency} {reais_text},{centavos:02d}"


def render_table(transactions: Sequence[Transaction], currency: str = "R$") -> str:
    headers = ("ID", "Data", "Tipo", "Categoria", "Valor", "Descrição")
    rows = []
    for tx in transactions:
        signed = tx.amount_cents if tx.kind is TransactionType.INCOME else -tx.amount_cents
        rows.append(
            (
                str(tx.id),
                tx.occurred_on.strftime("%d/%m/%Y"),
                tx.kind.value,
                tx.category,
                format_money(signed, currency),
                tx.description,
            )
        )

    widths = [max([len(h)] + [len(row[i]) for row in rows]) for i, h in enumerate(headers)]
    value_column = 4  # valores monetários ficam alinhados à direita

    def line(cells: Sequence[str]) -> str:
        parts = [
            cell.rjust(width) if i == value_column else cell.ljust(width)
            for i, (cell, width) in enumerate(zip(cells, widths, strict=True))
        ]
        return "  ".join(parts).rstrip()

    separator = "  ".join("-" * width for width in widths)
    return "\n".join([line(headers), separator, *(line(row) for row in rows)])


def render_summary(summary: Summary, currency: str, title: str) -> str:
    values = {
        "Receitas": format_money(summary.income_cents, currency),
        "Despesas": format_money(summary.expense_cents, currency),
        "Saldo": format_money(summary.balance_cents, currency),
    }
    width = max(len(value) for value in values.values())
    lines = [title]
    for label, value in values.items():
        lines.append(f"  {label + ':':<10}{value:>{width}}")

    if summary.expenses_by_category:
        lines += ["", "Despesas por categoria"]
        name_width = max(len(name) for name in summary.expenses_by_category)
        amounts = {
            name: format_money(cents, currency)
            for name, cents in summary.expenses_by_category.items()
        }
        amount_width = max(len(text) for text in amounts.values())
        for name, cents in summary.expenses_by_category.items():
            percent = f"{cents / summary.expense_cents * 100:5.1f}".replace(".", ",")
            lines.append(f"  {name:<{name_width}}  {amounts[name]:>{amount_width}}  {percent}%")
    return "\n".join(lines)
