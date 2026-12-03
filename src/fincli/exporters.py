"""Exportação das transações para arquivos JSON e CSV."""

from __future__ import annotations

import csv
import json
from collections.abc import Sequence
from pathlib import Path

from fincli.models import Transaction

FIELDS = ("id", "date", "type", "category", "amount", "description")


def _to_row(tx: Transaction) -> dict[str, object]:
    return {
        "id": tx.id,
        "date": tx.occurred_on.isoformat(),
        "type": tx.kind.value,
        "category": tx.category,
        "amount": f"{tx.amount_cents // 100}.{tx.amount_cents % 100:02d}",
        "description": tx.description,
    }


def export_json(transactions: Sequence[Transaction], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = [_to_row(tx) for tx in transactions]
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def export_csv(transactions: Sequence[Transaction], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(_to_row(tx) for tx in transactions)


EXPORTERS = {"json": export_json, "csv": export_csv}
