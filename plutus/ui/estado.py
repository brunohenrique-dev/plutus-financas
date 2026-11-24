"""Objetos compartilhados entre as páginas (banco de dados e IA)."""

from __future__ import annotations

import os

import streamlit as st

from plutus.core.database import CAMINHO_PADRAO, Banco
from plutus.core.ml import ClassificadorIA


@st.cache_resource
def obter_banco(caminho: str) -> Banco:
    """Cria o acesso ao banco uma vez só (o Streamlit guarda em cache)."""
    return Banco(caminho)


def banco() -> Banco:
    # A variável de ambiente PLUTUS_DB permite usar outro arquivo (ex.: nos testes).
    return obter_banco(os.environ.get("PLUTUS_DB", str(CAMINHO_PADRAO)))


def ia() -> ClassificadorIA:
    """O classificador fica na sessão do usuário (some ao fechar o navegador)."""
    if "ia" not in st.session_state:
        st.session_state["ia"] = ClassificadorIA()
    classificador: ClassificadorIA = st.session_state["ia"]
    return classificador
