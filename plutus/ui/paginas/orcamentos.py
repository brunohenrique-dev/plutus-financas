"""Página de orçamentos mensais por categoria."""

from __future__ import annotations

import streamlit as st

from plutus.core import budgets
from plutus.core.formatting import format_brl, format_month, format_percent
from plutus.core.models import CATEGORIAS_PADRAO, Orcamento
from plutus.ui import estado

ICONES = {budgets.Nivel.OK: "🟢", budgets.Nivel.ATENCAO: "🟡", budgets.Nivel.ESTOURADO: "🔴"}


def pagina() -> None:
    banco = estado.banco()
    st.title("Orçamentos")
    st.write(
        "Defina quanto quer gastar **por mês** em cada categoria. O Plutus avisa quando "
        "você passa de **80%** (atenção) e de **100%** (estourou)."
    )
    df = banco.listar_transacoes()

    with st.form("novo_orcamento", clear_on_submit=True):
        categorias = sorted(set(CATEGORIAS_PADRAO) | set(df["categoria"]))
        c1, c2, c3 = st.columns([2, 1, 1], vertical_alignment="bottom")
        categoria = c1.selectbox("Categoria", categorias)
        limite = c2.number_input("Limite mensal (R$)", min_value=1.0, value=500.0, step=50.0)
        if c3.form_submit_button("Salvar orçamento", type="primary"):
            banco.salvar_orcamento(Orcamento(categoria=categoria, limite=limite))
            st.toast(f"Orçamento de {categoria}: {format_brl(limite)} por mês.")
            st.rerun()

    orcamentos = banco.listar_orcamentos()
    if not orcamentos:
        st.info("Nenhum orçamento ainda. Crie o primeiro acima.")
        return
    if df.empty:
        st.info("Os orçamentos aparecem aqui assim que houver lançamentos.")
        return

    meses = sorted(df["data"].dt.strftime("%Y-%m").unique(), reverse=True)
    mes = st.selectbox("Mês", meses, format_func=lambda m: format_month(m).capitalize())
    situacoes = budgets.situacao_do_mes(df, orcamentos, mes)
    total_limite = sum(s.limite for s in situacoes)
    total_gasto = sum(s.gasto for s in situacoes)
    st.caption(
        f"Total orçado: {format_brl(total_limite)} · gasto nessas categorias: "
        f"{format_brl(total_gasto)} ({format_percent(total_gasto / total_limite)})"
    )

    for s in situacoes:
        with st.container(border=True):
            c1, c2, c3 = st.columns([3, 1.2, 0.5], vertical_alignment="center")
            c1.markdown(
                f"**{ICONES[s.nivel]} {s.categoria}** · {format_brl(s.gasto)} de "
                f"{format_brl(s.limite)}"
            )
            c1.progress(min(s.percentual, 1.0))
            if s.nivel is budgets.Nivel.ESTOURADO:
                c2.error(f"{format_percent(s.percentual)} · passou {format_brl(-s.restante)}")
            elif s.nivel is budgets.Nivel.ATENCAO:
                c2.warning(f"{format_percent(s.percentual)} · restam {format_brl(s.restante)}")
            else:
                c2.success(f"{format_percent(s.percentual)} · restam {format_brl(s.restante)}")
            if c3.button("🗑️", key=f"remover_{s.categoria}", help="Remover orçamento"):
                banco.remover_orcamento(s.categoria)
                st.rerun()
