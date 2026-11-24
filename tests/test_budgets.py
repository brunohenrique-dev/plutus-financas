import pandas as pd
import pytest

from plutus.core.budgets import Nivel, SituacaoOrcamento, alertas, situacao_do_mes
from plutus.core.models import Orcamento


@pytest.mark.parametrize(
    ("gasto", "nivel"),
    [
        (0, Nivel.OK),
        (79.99, Nivel.OK),
        (80, Nivel.ATENCAO),
        (99.9, Nivel.ATENCAO),
        (100, Nivel.ESTOURADO),
        (250, Nivel.ESTOURADO),
    ],
)
def test_niveis(gasto: float, nivel: Nivel) -> None:
    assert SituacaoOrcamento("Lazer", 100, gasto).nivel is nivel


def test_mensagens() -> None:
    assert "estourado" in SituacaoOrcamento("Lazer", 100, 120).mensagem()
    assert "Restam R$ 10,00" in SituacaoOrcamento("Lazer", 100, 90).mensagem()
    assert "dentro do orçamento" in SituacaoOrcamento("Lazer", 100, 10).mensagem()


def test_situacao_do_mes(df_simples: pd.DataFrame) -> None:
    orcamentos = [
        Orcamento(categoria="Mercado", limite=500),
        Orcamento(categoria="Alimentação", limite=350),
        Orcamento(categoria="Lazer", limite=500),
        Orcamento(categoria="Saúde", limite=200),
    ]
    situacoes = situacao_do_mes(df_simples, orcamentos, "2026-10")
    assert [s.categoria for s in situacoes] == ["Mercado", "Alimentação", "Lazer", "Saúde"]
    assert situacoes[0].gasto == 600 and situacoes[0].restante == -100
    assert [s.categoria for s in alertas(situacoes)] == ["Mercado", "Alimentação"]
    assert situacoes[-1].gasto == 0
