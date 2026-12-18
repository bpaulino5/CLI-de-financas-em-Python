"""Modelos de domínio e regras de validação.

Esta camada não conhece SQLite nem argarpse: só regras de negócio.
Valores monetários são guardados em Centavos (int) para evitar erros 
de arredondamento que acontecem comm float.
"""

from __future__ import annotations

from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from enum import Enum


class FinCliError(Exception):
    """Base de todos os erros esperados da aplicação."""


class ValidationError(FinCliError):
    """Dados informados pelo usuário são inválidos."""


class NotFoundError(FinCliError):
    """O registro pedido não existe."""


class TransactionType(str, Enum):
    INCOME = "receita"
    EXPENSE = "despesa"


@dataclass(frozen=True)
class Transaction:
    amount_cents: int
    category: str
    kind: TransactionType
    occurred_on: date
    description: str = ""
    id: int | None = None

    def __post_init__(self) -> None:
        if self.amount_cents <= 0:
            raise ValidationError("O valor deve ser maior que zero.")
        category = self.category.strip().lower()
        if not category:
            raise ValidationError("A categoria não pode ser vazia.")
        # O dataclass é frozen, então normalizamos via object.__setattr__.
        object.__setattr__(self, "category", category)
        object.__setattr__(self, "description", self.description.strip())


def parse_amount(text: str) -> int:
    """Converte '45.90' ou '45,90' em centavos (4590)."""
    normalized = text.strip().replace(",", ".")
    try:
        value = Decimal(normalized)
    except InvalidOperation:
        raise ValidationError(
            f"Valor inválido: {text!r}. Use algo como 45.90 ou 45,90."
        ) from None
    if not value.is_finite():
        raise ValidationError(f"Valor inválido: {text!r}.")
    cents = int((value * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    if cents <= 0:
        raise ValidationError("O valor deve ser maior que zero.")
    return cents


def parse_date(text: str) -> date:
    """Converte 'AAAA-MM-DD' em date."""
    try:
        return date.fromisoformat(text.strip())
    except ValueError:
        raise ValidationError(f"Data inválida: {text!r}. Use o formato AAAA-MM-DD.") from None


def parse_month(text: str) -> tuple[date, date]:
    """Converte 'AAAA-MM' no primeiro e no último dia do mês."""
    try:
        year_text, month_text = text.strip().split("-")
        year, month = int(year_text), int(month_text)
        first = date(year, month, 1)
    except ValueError:
        raise ValidationError(f"Mês inválido: {text!r}. Use o formato AAAA-MM.") from None
    return first, date(year, month, monthrange(year, month)[1])


def parse_positive_int(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        raise ValidationError(f"Número inválido: {text!r}.") from None
    if value <= 0:
        raise ValidationError("O número deve ser maior que zero.")
    return value
