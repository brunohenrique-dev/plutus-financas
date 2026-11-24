"""Ponto de entrada do Plutus.

Rode com:  streamlit run app.py
"""

import streamlit as st

from plutus.ui.paginas import categorias, importar, lancamentos, orcamentos, painel, relatorios

st.set_page_config(page_title="Plutus · Finanças pessoais", page_icon="💜", layout="wide")

paginas = [
    st.Page(painel.pagina, title="Painel", icon="📊", url_path="painel", default=True),
    st.Page(lancamentos.pagina, title="Lançamentos", icon="🧾", url_path="lancamentos"),
    st.Page(importar.pagina, title="Importar extrato", icon="📥", url_path="importar"),
    st.Page(orcamentos.pagina, title="Orçamentos", icon="🎯", url_path="orcamentos"),
    st.Page(categorias.pagina, title="Categorias e regras", icon="🏷️", url_path="categorias"),
    st.Page(relatorios.pagina, title="Relatórios", icon="📄", url_path="relatorios"),
]

st.logo("assets/logo.svg", size="large", icon_image="assets/icone.svg")

st.navigation(paginas).run()

with st.sidebar:
    st.divider()
    st.caption(
        "Plutus · controle de finanças pessoais em Python. Os dados de demonstração são fictícios."
    )
