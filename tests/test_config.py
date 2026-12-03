from pathlib import Path

from fincli.config import DEFAULT_DB_PATH, load_settings


def test_defaults_when_nothing_is_set(tmp_path):
    settings = load_settings(environ={}, env_file=tmp_path / "missing.env")
    assert settings.db_path == DEFAULT_DB_PATH
    assert settings.currency == "R$"
    assert settings.default_category == "outros"


def test_reads_values_from_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        '# comentário\nFINCLI_DB_PATH=./meu.db\nFINCLI_CURRENCY="US$"\n\nlinha-invalida\n',
        encoding="utf-8",
    )
    settings = load_settings(environ={}, env_file=env_file)
    assert settings.db_path == Path("./meu.db")
    assert settings.currency == "US$"


def test_real_environment_wins_over_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("FINCLI_CURRENCY=US$\n", encoding="utf-8")
    settings = load_settings(environ={"FINCLI_CURRENCY": "EUR"}, env_file=env_file)
    assert settings.currency == "EUR"
