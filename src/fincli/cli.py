"""Interface de linha de comando (argparse).

Esta camada só traduz argumentos em chamadas às demais camadas
e imprime o resultado. Nenhuma regra de negócio mora aqui.
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from collections.abc import Callable, Sequence
from datetime import date
from pathlib import Path
from typing import TypeVar

from fincli import __version__
from fincli.config import Settings, load_settings
from fincli.exporters import EXPORTERS
from fincli.formatting import format_money, render_summary, render_table
from fincli.models import (
    FinCliError,
    NotFoundError,
    Transaction,
    TransactionType,
    ValidationError,
    parse_amount,
    parse_date,
    parse_month,
    parse_positive_int,
)
from fincli.services import summarize
from fincli.storage import TransactionFilter, TransactionRepository

T = TypeVar("T")
KINDS = [kind.value for kind in TransactionType]


def _argtype(parser_fn: Callable[[str], T]) -> Callable[[str], T]:
    """Adapta uma função de parsing do domínio para o formato esperado pelo argparse."""

    def convert(text: str) -> T:
        try:
            return parser_fn(text)
        except ValidationError as exc:
            raise argparse.ArgumentTypeError(str(exc)) from None

    convert.__name__ = parser_fn.__name__.removeprefix("parse_")
    return convert


_amount = _argtype(parse_amount)
_date = _argtype(parse_date)
_month = _argtype(parse_month)
_positive_int = _argtype(parse_positive_int)


def build_parser() -> argparse.ArgumentParser:
    # Parser "pai": filtros compartilhados por list, summary e export.
    filters = argparse.ArgumentParser(add_help=False)
    filters.add_argument("-c", "--category", help="filtra por categoria")
    filters.add_argument("-t", "--type", dest="kind", choices=KINDS, help="receita ou despesa")
    filters.add_argument("--from", dest="date_from", type=_date, help="data inicial (AAAA-MM-DD)")
    filters.add_argument("--to", dest="date_to", type=_date, help="data final (AAAA-MM-DD)")
    filters.add_argument("--month", type=_month, help="mês inteiro (AAAA-MM)")

    parser = argparse.ArgumentParser(
        prog="fin", description="Controle de finanças pessoais pelo terminal."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMANDO")

    add = commands.add_parser("add", help="registra uma receita ou despesa")
    add.add_argument("amount", type=_amount, help="valor, ex.: 45.90 ou 45,90")
    add.add_argument("-c", "--category", help="categoria (padrão: FINCLI_DEFAULT_CATEGORY)")
    add.add_argument("-d", "--description", default="", help="descrição opcional")
    add.add_argument("-t", "--type", dest="kind", choices=KINDS, default="despesa")
    add.add_argument("--date", type=_date, help="data (AAAA-MM-DD); padrão: hoje")
    add.set_defaults(handler=cmd_add)

    list_ = commands.add_parser("list", parents=[filters], help="lista transações")
    list_.add_argument("-n", "--limit", type=_positive_int, help="máximo de linhas")
    list_.set_defaults(handler=cmd_list)

    summary = commands.add_parser("summary", parents=[filters], help="resumo de receitas e gastos")
    summary.set_defaults(handler=cmd_summary)

    delete = commands.add_parser("delete", help="remove uma transação pelo ID")
    delete.add_argument("id", type=_positive_int)
    delete.set_defaults(handler=cmd_delete)

    export = commands.add_parser("export", parents=[filters], help="exporta para JSON ou CSV")
    export.add_argument("-f", "--format", choices=sorted(EXPORTERS), default="json")
    export.add_argument("-o", "--output", type=Path, required=True, help="arquivo de saída")
    export.set_defaults(handler=cmd_export)

    return parser


def _build_filter(args: argparse.Namespace) -> TransactionFilter:
    date_from, date_to = args.date_from, args.date_to
    if args.month:
        if date_from or date_to:
            raise ValidationError("Use --month ou --from/--to, não os dois juntos.")
        date_from, date_to = args.month
    if date_from and date_to and date_from > date_to:
        raise ValidationError("--from deve ser anterior ou igual a --to.")
    return TransactionFilter(
        category=args.category,
        kind=TransactionType(args.kind) if args.kind else None,
        date_from=date_from,
        date_to=date_to,
        limit=getattr(args, "limit", None),
    )


def _describe_period(filters: TransactionFilter) -> str:
    if filters.date_from and filters.date_to:
        return f"{filters.date_from:%d/%m/%Y} a {filters.date_to:%d/%m/%Y}"
    if filters.date_from:
        return f"desde {filters.date_from:%d/%m/%Y}"
    if filters.date_to:
        return f"até {filters.date_to:%d/%m/%Y}"
    return "todo o período"


def cmd_add(args: argparse.Namespace, repo: TransactionRepository, settings: Settings) -> int:
    transaction = Transaction(
        amount_cents=args.amount,
        category=args.category or settings.default_category,
        kind=TransactionType(args.kind),
        occurred_on=args.date or date.today(),
        description=args.description,
    )
    saved = repo.add(transaction)
    print(
        f"{saved.kind.value.capitalize()} #{saved.id} registrada: "
        f"{format_money(saved.amount_cents, settings.currency)} "
        f"em '{saved.category}' ({saved.occurred_on:%d/%m/%Y})."
    )
    return 0


def cmd_list(args: argparse.Namespace, repo: TransactionRepository, settings: Settings) -> int:
    transactions = repo.list(_build_filter(args))
    if not transactions:
        print("Nenhuma transação encontrada.")
        return 0
    print(render_table(transactions, settings.currency))
    print(f"\n{len(transactions)} transação(ões).")
    return 0


def cmd_summary(args: argparse.Namespace, repo: TransactionRepository, settings: Settings) -> int:
    filters = _build_filter(args)
    transactions = repo.list(filters)
    if not transactions:
        print("Nenhuma transação encontrada.")
        return 0
    title = f"Resumo ({_describe_period(filters)})"
    print(render_summary(summarize(transactions), settings.currency, title))
    return 0


def cmd_delete(args: argparse.Namespace, repo: TransactionRepository, settings: Settings) -> int:
    if not repo.delete(args.id):
        raise NotFoundError(f"Transação #{args.id} não encontrada.")
    print(f"Transação #{args.id} removida.")
    return 0


def cmd_export(args: argparse.Namespace, repo: TransactionRepository, settings: Settings) -> int:
    transactions = repo.list(_build_filter(args))
    EXPORTERS[args.format](transactions, args.output)
    print(f"{len(transactions)} transação(ões) exportada(s) para {args.output}.")
    return 0


def main(argv: Sequence[str] | None = None, settings: Settings | None = None) -> int:
    """Ponto de entrada. Recebe `settings` por parâmetro para facilitar os testes."""
    args = build_parser().parse_args(argv)
    settings = settings or load_settings()
    try:
        repo = TransactionRepository(settings.db_path)
        return args.handler(args, repo, settings)
    except FinCliError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    except (sqlite3.Error, OSError) as exc:
        print(f"Erro de armazenamento: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
