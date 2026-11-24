from datetime import date

import pytest
from pydantic import ValidationError

from plutus.core.models import Orcamento, Regra, Transacao


def test_transacao_limpa_textos_e_arredonda() -> None:
    t = Transacao(data=date(2026, 1, 2), descricao="  Padaria   Central ", valor=-10.567)
    assert t.descricao == "Padaria Central"
    assert t.valor == -10.57
    assert t.categoria == "Outros"
    assert not t.eh_receita


def test_transacao_receita() -> None:
    assert Transacao(data=date(2026, 1, 2), descricao="Salário", valor=100).eh_receita


@pytest.mark.parametrize(
    "dados",
    [
        {"descricao": "", "valor": 10},
        {"descricao": "   ", "valor": 10},
        {"descricao": "Algo", "valor": 0},
        {"descricao": "Algo", "valor": 10, "categoria": " "},
    ],
)
def test_transacao_invalida(dados: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        Transacao(data=date(2026, 1, 2), **dados)  # type: ignore[arg-type]


def test_regra_e_orcamento() -> None:
    assert Regra(palavra_chave="  pet   shop ", categoria="Pets").palavra_chave == "pet shop"
    with pytest.raises(ValidationError):
        Regra(palavra_chave="x", categoria="Pets")
    with pytest.raises(ValidationError):
        Orcamento(categoria="Lazer", limite=0)
