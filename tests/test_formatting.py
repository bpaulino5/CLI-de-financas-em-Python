import pytest

from fincli.formatting import format_money, render_table


@pytest.mark.parametrize(
    ("cents", "expected"),
    [
        (0, "R$ 0,00"),
        (5, "R$ 0,05"),
        (4590, "R$ 45,90"),
        (123456789, "R$ 1.234.567,89"),
        (-4590, "-R$ 45,90"),
    ],
)
def test_format_money(cents, expected):
    assert format_money(cents) == expected


def test_render_table_marks_expenses_as_negative(repo, make_tx):
    saved = repo.add(make_tx(amount=4590, description="almoço"))
    table = render_table([saved])
    assert "-R$ 45,90" in table
    assert "almoço" in table
    assert table.splitlines()[0].startswith("ID")
