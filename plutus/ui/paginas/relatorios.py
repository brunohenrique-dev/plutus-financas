"""Página de relatórios: PDF mensal e exportação para CSV/Excel."""

from __future__ import annotations

import streamlit as st

from plutus.core import analytics, exporters, report
from plutus.core.formatting import format_brl, format_month
from plutus.ui import componentes, estado


def pagina() -> None:
    banco = estado.banco()
    st.title("Relatórios e exportação")
    df = banco.listar_transacoes()
    if df.empty:
        st.info("Ainda não há lançamentos para gerar relatórios.")
        return

    with st.container(border=True):
        st.subheader("📄 Relatório mensal em PDF")
        st.write("Resumo do mês com receitas, despesas, gráficos, orçamentos e maiores gastos.")
        meses = sorted(df["data"].dt.strftime("%Y-%m").unique(), reverse=True)
        c1, c2 = st.columns([2, 1], vertical_alignment="bottom")
        mes = c1.selectbox(
            "Mês do relatório", meses, format_func=lambda m: format_month(m).capitalize()
        )
        if c2.button("Gerar PDF", type="primary", icon="⚙️"):
            with st.spinner("Montando o relatório..."):
                st.session_state["pdf"] = (
                    mes,
                    report.gerar_relatorio_mensal(df, mes, banco.listar_orcamentos()),
                )
        gerado = st.session_state.get("pdf")
        if gerado and gerado[0] == mes:
            st.download_button(
                "Baixar relatório",
                gerado[1],
                file_name=f"plutus-{mes}.pdf",
                mime="application/pdf",
                icon="⬇️",
            )

    with st.container(border=True):
        st.subheader("📊 Exportar lançamentos")
        st.write("Use os filtros da barra lateral para escolher o que exportar.")
        filtrado = componentes.filtros(df, "relatorios")
        r = analytics.resumo(filtrado)
        st.caption(f"{r.quantidade} lançamentos · saldo {format_brl(r.saldo)}")
        c1, c2, _ = st.columns([1, 1, 2])
        c1.download_button(
            "CSV (Excel BR)",
            exporters.para_csv(filtrado),
            file_name="plutus-lancamentos.csv",
            mime="text/csv",
            icon="🧾",
            disabled=filtrado.empty,
        )
        c2.download_button(
            "Planilha Excel",
            exporters.para_excel(filtrado),
            file_name="plutus-lancamentos.xlsx",
            icon="📗",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            disabled=filtrado.empty,
        )

    with st.expander("⚠️ Zona de perigo"):
        st.write("Apaga todos os lançamentos e orçamentos deste computador. As regras ficam.")
        confirmado = st.checkbox("Entendo que isso não pode ser desfeito")
        if st.button("Apagar todos os dados", disabled=not confirmado):
            banco.apagar_tudo()
            st.session_state.pop("pdf", None)
            st.rerun()
