"""Cálculos do painel com pandas: filtros, totais e agrupamentos.

Todas as funções recebem a tabela de lançamentos (``DataFrame``) com as
colunas ``data``, ``descricao``, ``valor``, ``categoria`` e ``conta``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import pandas as pd

from plutus.core.formatting import normalize_text


@dataclass
class Resumo:
    receitas: float
    despesas: float  # número positivo (soma dos gastos)
    saldo: float
    taxa_economia: float | None  # quanto da renda sobrou (0 a 1)
    quantidade: int


def filtrar(
    df: pd.DataFrame,
    inicio: date | None = None,
    fim: date | None = None,
    categorias: list[str] | None = None,
    busca: str = "",
    tipo: str = "todos",  # "todos", "receitas" ou "despesas"
) -> pd.DataFrame:
    """Aplica os filtros de período, categoria, texto e tipo."""
    mascara = pd.Series(True, index=df.index)
    if inicio is not None:
        mascara &= df["data"] >= pd.Timestamp(inicio)
    if fim is not None:
        mascara &= df["data"] <= pd.Timestamp(fim)
    if categorias:
        mascara &= df["categoria"].isin(categorias)
    if busca.strip():
        termo = normalize_text(busca)
        mascara &= df["descricao"].map(normalize_text).str.contains(termo, regex=False)
    if tipo == "receitas":
        mascara &= df["valor"] > 0
    elif tipo == "despesas":
        mascara &= df["valor"] < 0
    return df.loc[mascara].copy()


def resumo(df: pd.DataFrame) -> Resumo:
    receitas = float(df.loc[df["valor"] > 0, "valor"].sum())
    despesas = float(-df.loc[df["valor"] < 0, "valor"].sum())
    saldo = receitas - despesas
    taxa = saldo / receitas if receitas > 0 else None
    return Resumo(round(receitas, 2), round(despesas, 2), round(saldo, 2), taxa, len(df))


def com_mes(df: pd.DataFrame) -> pd.DataFrame:
    """Adiciona a coluna ``mes`` no formato '2026-11'."""
    novo = df.copy()
    novo["mes"] = novo["data"].dt.strftime("%Y-%m")
    return novo


def gastos_por_categoria(df: pd.DataFrame) -> pd.DataFrame:
    """Total gasto por categoria (só despesas), do maior para o menor."""
    despesas = df[df["valor"] < 0]
    totais = (-despesas.groupby("categoria")["valor"].sum()).sort_values(ascending=False)
    tabela = pd.DataFrame({"categoria": totais.index, "total": totais.to_numpy()})
    soma = tabela["total"].sum()
    tabela["percentual"] = tabela["total"] / soma if soma else 0.0
    return tabela


def receitas_despesas_por_mes(df: pd.DataFrame) -> pd.DataFrame:
    """Receitas, despesas e saldo de cada mês, mais o saldo acumulado."""
    base = com_mes(df)
    receitas = base[base["valor"] > 0].groupby("mes")["valor"].sum()
    despesas = -base[base["valor"] < 0].groupby("mes")["valor"].sum()
    tabela = pd.DataFrame({"receitas": receitas, "despesas": despesas}).fillna(0.0)
    tabela = tabela.sort_index()
    tabela["saldo"] = tabela["receitas"] - tabela["despesas"]
    tabela["saldo_acumulado"] = tabela["saldo"].cumsum()
    resultado: pd.DataFrame = tabela.reset_index(names="mes")
    return resultado


def evolucao_por_categoria(df: pd.DataFrame) -> pd.DataFrame:
    """Gasto de cada categoria em cada mês (formato "longo", bom para gráficos)."""
    base = com_mes(df[df["valor"] < 0])
    totais = (-base.groupby(["mes", "categoria"])["valor"].sum()).rename("total")
    tabela = totais.reset_index()
    return tabela.sort_values(["mes", "total"], ascending=[True, False], ignore_index=True)


def saldo_diario(df: pd.DataFrame) -> pd.DataFrame:
    """Saldo acumulado dia a dia no período."""
    por_dia = df.groupby(df["data"].dt.normalize())["valor"].sum().sort_index()
    return pd.DataFrame({"data": por_dia.index, "saldo": por_dia.cumsum().to_numpy()})


def maiores_despesas(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """As ``n`` maiores despesas individuais."""
    despesas = df[df["valor"] < 0].copy()
    despesas["gasto"] = -despesas["valor"]
    colunas = ["data", "descricao", "categoria", "conta", "gasto"]
    return despesas.nlargest(n, "gasto")[colunas].reset_index(drop=True)


def comparar_com_mes_anterior(df: pd.DataFrame, mes: str) -> float | None:
    """Variação percentual das despesas de ``mes`` em relação ao mês anterior."""
    tabela = receitas_despesas_por_mes(df)
    despesas = dict(zip(tabela["mes"], tabela["despesas"], strict=True))
    anterior = (pd.Period(mes, "M") - 1).strftime("%Y-%m")
    if mes not in despesas or not despesas.get(anterior):
        return None
    return float(despesas[mes]) / float(despesas[anterior]) - 1
