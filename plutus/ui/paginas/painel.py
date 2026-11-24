"""Página inicial: painel com indicadores, alertas e gráficos."""

from __future__ import annotations

import streamlit as st

from plutus.core import analytics, servicos
from plutus.core.formatting import format_brl, format_percent
from plutus.ui import componentes, estado, graficos


def boas_vindas() -> None:
    """Tela mostrada quando ainda não há nenhum lançamento."""
    st.title("Bem-vindo ao Plutus 💜")
    st.write(
        "O Plutus organiza suas finanças: importe o extrato do banco em CSV, "
        "veja para onde vai o seu dinheiro e acompanhe os orçamentos de cada categoria."
    )
    col1, col2 = st.columns(2)
    with col1, st.container(border=True):
        st.subheader("Quero testar agora")
        st.write("Carrega 6 meses de lançamentos **fictícios** de três contas diferentes.")
        if st.button("Carregar dados de demonstração", type="primary", icon="✨"):
            total = servicos.carregar_demo(estado.banco())
            st.toast(f"{total} lançamentos de demonstração carregados!")
            st.rerun()
    with col2, st.container(border=True):
        st.subheader("Quero usar os meus dados")
        st.write(
            "Exporte o extrato do seu banco em CSV e use a página **📥 Importar extrato** "
            "no menu ao lado. Também dá para lançar receitas e despesas à mão em "
            "**🧾 Lançamentos**."
        )


def pagina() -> None:
    banco = estado.banco()
    df = banco.listar_transacoes()
    if df.empty:
        boas_vindas()
        return

    st.title("Painel")
    filtrado = componentes.filtros(df, "painel")
    if filtrado.empty:
        st.info("Nenhum lançamento encontrado com esses filtros.")
        return

    componentes.mostrar_alertas(banco, df)

    r = analytics.resumo(filtrado)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Receitas", format_brl(r.receitas), border=True)
    c2.metric("Despesas", format_brl(r.despesas), border=True)
    c3.metric(
        "Saldo",
        format_brl(r.saldo),
        border=True,
        help="Receitas menos despesas no período filtrado.",
    )
    c4.metric(
        "Taxa de economia",
        format_percent(r.taxa_economia) if r.taxa_economia is not None else "—",
        border=True,
        help="Quanto da renda sobrou no período (saldo ÷ receitas).",
    )

    esquerda, direita = st.columns([1, 1.4])
    with esquerda, st.container(border=True):
        st.subheader("Gastos por categoria")
        categorias = analytics.gastos_por_categoria(filtrado)
        if categorias.empty:
            st.caption("Sem despesas no período.")
        else:
            st.plotly_chart(graficos.rosca_categorias(categorias), width="stretch")
    with direita, st.container(border=True):
        st.subheader("Receitas x despesas por mês")
        mensal = analytics.receitas_despesas_por_mes(filtrado)
        st.plotly_chart(graficos.barras_mensais(mensal), width="stretch")

    with st.container(border=True):
        st.subheader("Evolução dos gastos por categoria")
        evolucao = analytics.evolucao_por_categoria(filtrado)
        principais = list(categorias["categoria"].head(5)) if not categorias.empty else []
        escolhidas = st.multiselect(
            "Categorias no gráfico",
            sorted(evolucao["categoria"].unique()),
            default=principais,
            key="painel_evolucao",
        )
        if escolhidas:
            st.plotly_chart(graficos.evolucao_categorias(evolucao, escolhidas), width="stretch")

    esquerda, direita = st.columns([1.2, 1])
    with esquerda, st.container(border=True):
        st.subheader("Saldo acumulado no período")
        st.plotly_chart(graficos.linha_saldo(analytics.saldo_diario(filtrado)), width="stretch")
    with direita, st.container(border=True):
        st.subheader("Maiores despesas")
        top = analytics.maiores_despesas(filtrado, 8).drop(columns="conta")
        st.dataframe(componentes.tabela_para_exibir(top), hide_index=True, width="stretch")
