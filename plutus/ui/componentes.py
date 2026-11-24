"""Peças reutilizadas pelas páginas: filtros, alertas e formatação de tabelas."""

from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from plutus.core import analytics, budgets
from plutus.core.database import Banco
from plutus.core.formatting import format_brl, format_date, format_month

PERIODOS = [
    "Mês mais recente",
    "Últimos 3 meses",
    "Últimos 6 meses",
    "Este ano",
    "Tudo",
    "Personalizado",
]


def intervalo_do_periodo(opcao: str, primeira: date, ultima: date) -> tuple[date, date]:
    """Converte a opção escolhida em datas de início e fim.

    A referência é a data do lançamento mais recente, para que os dados de
    demonstração apareçam mesmo que você abra o app em outro ano.
    """
    referencia = pd.Timestamp(ultima)
    if opcao == "Mês mais recente":
        inicio = referencia.replace(day=1)
    elif opcao == "Últimos 3 meses":
        inicio = (referencia - pd.DateOffset(months=2)).replace(day=1)
    elif opcao == "Últimos 6 meses":
        inicio = (referencia - pd.DateOffset(months=5)).replace(day=1)
    elif opcao == "Este ano":
        inicio = referencia.replace(month=1, day=1)
    else:
        return primeira, ultima
    return max(inicio.date(), primeira), ultima


def filtros(df: pd.DataFrame, chave: str, mostrar_tipo: bool = False) -> pd.DataFrame:
    """Desenha os filtros na barra lateral e devolve a tabela filtrada."""
    primeira, ultima = df["data"].min().date(), df["data"].max().date()
    with st.sidebar:
        st.subheader("Filtros")
        opcao = st.selectbox("Período", PERIODOS, index=2, key=f"{chave}_periodo")
        inicio, fim = intervalo_do_periodo(opcao, primeira, ultima)
        if opcao == "Personalizado":
            escolha = st.date_input(
                "De / até",
                (primeira, ultima),
                min_value=primeira,
                max_value=ultima,
                format="DD/MM/YYYY",
                key=f"{chave}_datas",
            )
            if isinstance(escolha, tuple) and len(escolha) == 2:
                inicio, fim = escolha
        else:
            st.caption(f"{format_date(inicio)} a {format_date(fim)}")
        categorias = st.multiselect(
            "Categorias",
            sorted(df["categoria"].unique()),
            placeholder="Todas",
            key=f"{chave}_categorias",
        )
        busca = st.text_input("Buscar na descrição", placeholder="ex.: ifood", key=f"{chave}_busca")
        tipo = "todos"
        if mostrar_tipo:
            rotulo = st.radio(
                "Tipo", ["Todos", "Receitas", "Despesas"], horizontal=True, key=f"{chave}_tipo"
            )
            tipo = rotulo.lower()
    return analytics.filtrar(df, inicio, fim, categorias, busca, tipo)


def mostrar_alertas(banco: Banco, df: pd.DataFrame) -> None:
    """Mostra os alertas de orçamento (80% e 100%) do mês mais recente."""
    orcamentos = banco.listar_orcamentos()
    if not orcamentos or df.empty:
        return
    mes = df["data"].max().strftime("%Y-%m")
    avisos = budgets.alertas(budgets.situacao_do_mes(df, orcamentos, mes))
    if not avisos:
        st.success(f"Todos os orçamentos de {format_month(mes)} estão abaixo de 80%. 👏")
        return
    estourados = sum(a.nivel is budgets.Nivel.ESTOURADO for a in avisos)
    titulo = (
        f"**Orçamentos de {format_month(mes)}:** {estourados} estourado(s) e "
        f"{len(avisos) - estourados} em atenção (80% ou mais)."
    )
    itens = "\n".join(
        f"- {'🔴' if a.nivel is budgets.Nivel.ESTOURADO else '🟡'} {a.mensagem()}" for a in avisos
    )
    caixa = st.error if estourados else st.warning
    caixa(f"{titulo}\n{itens}", icon="🚨" if estourados else "⚠️")


ROTULOS_ORIGEM = {"regra": "Regra", "ia": "IA", "manual": "Manual", "nenhuma": "—"}


def tabela_para_exibir(df: pd.DataFrame) -> pd.DataFrame:
    """Cópia da tabela pronta para a tela: datas dd/mm/aaaa e valores em R$."""
    tabela = df.copy()
    if "data" in tabela:
        tabela["data"] = tabela["data"].dt.strftime("%d/%m/%Y")
    for coluna in ("valor", "gasto", "total"):
        if coluna in tabela:
            tabela[coluna] = tabela[coluna].map(format_brl)
    if "origem_categoria" in tabela:
        tabela["origem_categoria"] = tabela["origem_categoria"].map(ROTULOS_ORIGEM)
    return tabela.rename(
        columns={
            "data": "Data",
            "descricao": "Descrição",
            "valor": "Valor",
            "categoria": "Categoria",
            "conta": "Conta",
            "origem_categoria": "Categorizado por",
            "gasto": "Valor",
            "total": "Total",
        }
    )
