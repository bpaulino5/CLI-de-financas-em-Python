import json

import pytest

from fincli.cli import main


def run(settings, *argv):
    return main(list(argv), settings=settings)


def test_add_and_list(settings, capsys):
    code = run(
        settings, "add", "45,90", "-c", "Alimentacao", "-d", "Almoço", "--date", "2026-12-01"
    )
    assert code == 0
    assert "R$ 45,90" in capsys.readouterr().out

    assert run(settings, "list") == 0
    out = capsys.readouterr().out
    assert "alimentacao" in out
    assert "01/12/2026" in out
    assert "1 transação(ões)." in out


def test_add_uses_default_category(settings, capsys):
    run(settings, "add", "10")
    assert "'outros'" in capsys.readouterr().out


def test_list_filters_by_month_and_type(settings, capsys):
    run(settings, "add", "100", "-c", "mercado", "--date", "2026-11-10")
    run(settings, "add", "200", "-c", "mercado", "--date", "2026-12-10")
    run(settings, "add", "5000", "-c", "salario", "-t", "receita", "--date", "2026-12-05")
    capsys.readouterr()

    run(settings, "list", "--month", "2026-12", "-t", "despesa")
    out = capsys.readouterr().out
    assert "1 transação(ões)." in out
    assert "10/12/2026" in out


def test_summary(settings, capsys):
    run(settings, "add", "5000", "-c", "salario", "-t", "receita", "--date", "2026-12-05")
    run(settings, "add", "300", "-c", "mercado", "--date", "2026-12-06")
    run(settings, "add", "100", "-c", "lazer", "--date", "2026-12-07")
    capsys.readouterr()

    assert run(settings, "summary", "--month", "2026-12") == 0
    out = capsys.readouterr().out
    assert "R$ 5.000,00" in out
    assert "R$ 4.600,00" in out
    assert "mercado" in out
    assert "75,0%" in out


def test_delete_existing_and_missing(settings, capsys):
    run(settings, "add", "10")
    capsys.readouterr()
    assert run(settings, "delete", "1") == 0
    assert run(settings, "delete", "1") == 1
    assert "não encontrada" in capsys.readouterr().err


def test_conflicting_period_options_return_error(settings, capsys):
    code = run(settings, "list", "--month", "2026-12", "--from", "2026-12-01")
    assert code == 1
    assert "Erro:" in capsys.readouterr().err


def test_invalid_amount_is_rejected_by_argparse(settings):
    with pytest.raises(SystemExit) as exc:
        run(settings, "add", "abc")
    assert exc.value.code == 2


def test_export_json_and_csv(settings, tmp_path, capsys):
    run(settings, "add", "45,90", "-c", "mercado", "-d", "pão", "--date", "2026-12-01")
    capsys.readouterr()

    json_path = tmp_path / "out" / "data.json"
    assert run(settings, "export", "-o", str(json_path)) == 0
    data = json.loads(json_path.read_text(encoding="utf-8"))
    assert data[0]["amount"] == "45.90"
    assert data[0]["description"] == "pão"

    csv_path = tmp_path / "data.csv"
    assert run(settings, "export", "-f", "csv", "-o", str(csv_path)) == 0
    lines = csv_path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "id,date,type,category,amount,description"
    assert lines[1].startswith("1,2026-12-01,despesa,mercado,45.90")
