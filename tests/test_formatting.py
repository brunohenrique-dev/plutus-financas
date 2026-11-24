from datetime import date

import pytest

from plutus.core.formatting import (
    format_brl,
    format_date,
    format_month,
    format_percent,
    normalize_text,
    parse_brl_number,
)


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        (0, "R$ 0,00"),
        (1234.5, "R$ 1.234,50"),
        (-80, "-R$ 80,00"),
        (1_000_000.987, "R$ 1.000.000,99"),
    ],
)
def test_format_brl(valor: float, esperado: str) -> None:
    assert format_brl(valor) == esperado


def test_format_brl_com_sinal() -> None:
    assert format_brl(10, com_sinal=True) == "+R$ 10,00"
    assert format_brl(-10, com_sinal=True) == "-R$ 10,00"


def test_datas_e_meses() -> None:
    assert format_date(date(2026, 3, 7)) == "07/03/2026"
    assert format_month("2026-11") == "novembro/2026"
    assert format_month("2026-03") == "março/2026"


def test_format_percent() -> None:
    assert format_percent(0.853) == "85,3%"


@pytest.mark.parametrize(
    ("texto", "decimal", "esperado"),
    [
        ("1.234,56", ",", 1234.56),
        ("-R$ 80,00", ",", -80.0),
        ("(15,90)", ",", -15.90),
        ("1234.56", ".", 1234.56),
        ("-1,234.56", ".", -1234.56),
        (" 7 ", ",", 7.0),
        (42, ",", 42.0),
    ],
)
def test_parse_brl_number(texto: str, decimal: str, esperado: float) -> None:
    assert parse_brl_number(texto, decimal) == pytest.approx(esperado)


@pytest.mark.parametrize("texto", ["", "abc", "1,2,3", "R$"])
def test_parse_brl_number_invalido(texto: str) -> None:
    with pytest.raises(ValueError):
        parse_brl_number(texto)


def test_normalize_text() -> None:
    assert normalize_text("  Pão   de AÇÚCAR ") == "pao de acucar"
