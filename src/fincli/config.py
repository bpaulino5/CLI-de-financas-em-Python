"""Configuração via variáveis de ambiente e arquivo .env (sem dependências externas)."""

from __future__ import annotations

import os
from collections.abc import MutableMapping
from dataclasses import dataclass
from pathlib import Path

DEFAULT_DB_PATH = Path.home() / ".fincli" / "fincli.db"
DEFAULT_ENV_FILE = Path(".env")


@dataclass(frozen=True)
class Settings:
    db_path: Path
    currency: str = "R$"
    default_category: str = "outros"


def load_env_file(
    path: Path = DEFAULT_ENV_FILE,
    environ: MutableMapping[str, str] | None = None,
) -> None:
    """Lê linhas CHAVE=valor de um .env.

    Variáveis que já existem no ambiente têm prioridade sobre o arquivo.
    """
    environ = os.environ if environ is None else environ
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        environ.setdefault(key.strip(), value.strip().strip("\"'"))


def load_settings(
    environ: MutableMapping[str, str] | None = None,
    env_file: Path = DEFAULT_ENV_FILE,
) -> Settings:
    environ = os.environ if environ is None else environ
    load_env_file(env_file, environ)
    raw_db_path = environ.get("FINCLI_DB_PATH")
    return Settings(
        db_path=Path(raw_db_path).expanduser() if raw_db_path else DEFAULT_DB_PATH,
        currency=environ.get("FINCLI_CURRENCY", "R$").strip() or "R$",
        default_category=environ.get("FINCLI_DEFAULT_CATEGORY", "outros").strip() or "outros",
    )
