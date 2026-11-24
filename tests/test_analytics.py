from datetime import date

import pandas as pd
import pytest

from plutus.core import analytics


def test_resumo(df_simples: pd.DataFrame) -> None:
    r = analytics.resumo(df_simples)
    assert (r.receitas, r.despesas, r.saldo, r.quantidade) == (10000, 1450, 8550, 7)
    assert r.taxa_economia == pytest.approx(0.855)


def test_resumo_sem_receitas(df_simples: pd.DataFrame) -> None:
    assert analytics.resumo(df_simples[df_simples["valor"] < 0]).taxa_economia is None


def test_filtros(df_simples: pd.DataFrame) -> None:
    assert len(analytics.filtrar(df_simples, inicio=date(2026, 10, 1))) == 4
    assert len(analytics.filtrar(df_simples, fim=date(2026, 9, 30))) == 3
    assert len(analytics.filtrar(df_simples, categorias=["Mercado"])) == 2
    assert len(analytics.filtrar(df_simples, busca="MERCADO")) == 2
    assert len(analytics.filtrar(df_simples, busca="   ")) == 7
    assert len(analytics.filtrar(df_simples, tipo="receitas")) == 2
    assert len(analytics.filtrar(df_simples, tipo="despesas")) == 5


def test_busca_sem_acento(df_simples: pd.DataFrame) -> None:
    assert len(analytics.filtrar(df_simples, busca="salario")) == 2


def test_gastos_por_categoria(df_simples: pd.DataFrame) -> None:
    tabela = analytics.gastos_por_categoria(df_simples)
    assert list(tabela["categoria"]) == ["Mercado", "Alimentação", "Lazer"]
    assert list(tabela["total"]) == [1000, 400, 50]
    assert tabela["percentual"].sum() == pytest.approx(1)


def test_receitas_despesas_por_mes(df_simples: pd.DataFrame) -> None:
    tabela = analytics.receitas_despesas_por_mes(df_simples)
    assert list(tabela["mes"]) == ["2026-09", "2026-10"]
    assert list(tabela["despesas"]) == [500, 950]
    assert list(tabela["saldo_acumulado"]) == [4500, 8550]


def test_evolucao_por_categoria(df_simples: pd.DataFrame) -> None:
    tabela = analytics.evolucao_por_categoria(df_simples)
    outubro = tabela[tabela["mes"] == "2026-10"]
    assert list(outubro["categoria"]) == ["Mercado", "Alimentação", "Lazer"]


def test_saldo_diario(df_simples: pd.DataFrame) -> None:
    tabela = analytics.saldo_diario(df_simples)
    assert tabela["saldo"].iloc[-1] == 8550
    assert len(tabela) == 7


def test_maiores_despesas(df_simples: pd.DataFrame) -> None:
    top = analytics.maiores_despesas(df_simples, 2)
    assert list(top["gasto"]) == [600, 400]


def test_comparar_com_mes_anterior(df_simples: pd.DataFrame) -> None:
    assert analytics.comparar_com_mes_anterior(df_simples, "2026-10") == pytest.approx(0.9)
    assert analytics.comparar_com_mes_anterior(df_simples, "2026-09") is None
