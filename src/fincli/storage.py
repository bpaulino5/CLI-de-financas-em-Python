"""Persistência em SQLite (somente biblioteca padrão).

Todas as consultas usam parâmetros (`?`), nunca f-strings com dados do usuário,
o que evita SQL injection.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path

from fincli.models import Transaction, TransactionType

SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    category     TEXT    NOT NULL,
    kind         TEXT    NOT NULL CHECK (kind IN ('receita', 'despesa')),
    occurred_on  TEXT    NOT NULL,
    description  TEXT    NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_transactions_occurred_on ON transactions (occurred_on);
"""


@dataclass(frozen=True)
class TransactionFilter:
    category: str | None = None
    kind: TransactionType | None = None
    date_from: date | None = None
    date_to: date | None = None
    limit: int | None = None


class TransactionRepository:
    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def add(self, transaction: Transaction) -> Transaction:
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO transactions (amount_cents, category, kind, occurred_on, description)"
                " VALUES (?, ?, ?, ?, ?)",
                (
                    transaction.amount_cents,
                    transaction.category,
                    transaction.kind.value,
                    transaction.occurred_on.isoformat(),
                    transaction.description,
                ),
            )
            return replace(transaction, id=cursor.lastrowid)

    def get(self, transaction_id: int) -> Transaction | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM transactions WHERE id = ?", (transaction_id,)
            ).fetchone()
        return _row_to_transaction(row) if row else None

    def delete(self, transaction_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
            return cursor.rowcount > 0

    def list(self, filters: TransactionFilter | None = None) -> list[Transaction]:
        filters = filters or TransactionFilter()
        clauses: list[str] = []
        params: list[object] = []

        if filters.category:
            clauses.append("category = ?")
            params.append(filters.category.strip().lower())
        if filters.kind:
            clauses.append("kind = ?")
            params.append(filters.kind.value)
        if filters.date_from:
            clauses.append("occurred_on >= ?")
            params.append(filters.date_from.isoformat())
        if filters.date_to:
            clauses.append("occurred_on <= ?")
            params.append(filters.date_to.isoformat())

        sql = "SELECT * FROM transactions"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY occurred_on DESC, id DESC"
        if filters.limit is not None:
            sql += " LIMIT ?"
            params.append(filters.limit)

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [_row_to_transaction(row) for row in rows]


def _row_to_transaction(row: sqlite3.Row) -> Transaction:
    return Transaction(
        id=row["id"],
        amount_cents=row["amount_cents"],
        category=row["category"],
        kind=TransactionType(row["kind"]),
        occurred_on=date.fromisoformat(row["occurred_on"]),
        description=row["description"],
    )
