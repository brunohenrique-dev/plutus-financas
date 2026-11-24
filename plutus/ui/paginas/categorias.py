"""Página de categorias: editor de regras e classificador com IA."""

from __future__ import annotations

import pandas as pd
import streamlit as st
from pydantic import ValidationError

from plutus.core import servicos
from plutus.core.formatting import format_percent
from plutus.core.models import Regra
from plutus.ui import estado


def editor_de_regras() -> None:
    banco = estado.banco()
    st.subheader("Regras de palavra-chave")
    st.write(
        "Se a descrição contém a **palavra-chave**, o lançamento vai para a **categoria**. "
        "Quando duas regras combinam, vence a palavra mais longa. Acentos e maiúsculas "
        "não importam. Para criar uma categoria nova, basta escrevê-la aqui."
    )
    regras = pd.DataFrame([r.model_dump(exclude={"id"}) for r in banco.listar_regras()])
    editada = st.data_editor(
        regras,
        num_rows="dynamic",
        hide_index=True,
        width="stretch",
        height=380,
        column_config={
            "palavra_chave": st.column_config.TextColumn("Palavra-chave", required=True),
            "categoria": st.column_config.TextColumn("Categoria", required=True),
        },
        key="editor_regras",
    )
    c1, c2, _ = st.columns([1, 1.3, 2])
    if c1.button("Salvar regras", type="primary"):
        try:
            novas = [
                Regra(palavra_chave=str(p), categoria=str(c))
                for p, c in editada.dropna().itertuples(index=False)
            ]
        except ValidationError:
            st.error("Toda regra precisa de palavra-chave (2+ letras) e categoria.")
            return
        total = banco.substituir_regras(novas)
        st.toast(f"{total} regras salvas.")
        st.rerun()
    if c2.button("Reaplicar regras aos lançamentos"):
        mudou = servicos.recategorizar(banco, estado.ia())
        st.success(
            f"{mudou} lançamentos mudaram de categoria. "
            "(Os que você categorizou à mão não são alterados.)"
        )


def painel_ia() -> None:
    banco = estado.banco()
    ia = estado.ia()
    st.subheader("Categorização com IA (opcional)")
    st.write(
        "O Plutus pode aprender com os lançamentos que você já categorizou e sugerir "
        "categorias para os que nenhuma regra reconhece. As **regras sempre vêm primeiro**: "
        "a IA só entra quando nenhuma regra encontra a categoria."
    )
    treino = servicos.dados_de_treino(banco.listar_transacoes())
    st.caption(
        f"{len(treino)} lançamentos disponíveis para treino, em "
        f"{treino['categoria'].nunique()} categorias."
    )

    if st.button("Treinar modelo", icon="🧠"):
        try:
            st.session_state["resultado_ia"] = servicos.treinar_ia(banco, ia)
        except ValueError as erro:
            st.error(str(erro))
    resultado = st.session_state.get("resultado_ia")
    if ia.treinado and resultado is not None:
        acuracia = format_percent(resultado.acuracia) if resultado.acuracia is not None else "—"
        st.success(
            f"Modelo treinado com {resultado.exemplos} exemplos de "
            f"{resultado.categorias} categorias. Acurácia estimada: {acuracia}."
        )
        teste = st.text_input("Teste uma descrição", value="Pet Shop Bicho Feliz")
        if teste:
            sugestao = ia.sugerir(teste)
            if sugestao:
                st.info(
                    f"Sugestão: **{sugestao.categoria}** "
                    f"(confiança {format_percent(sugestao.confianca)})"
                )
            else:
                st.info("Confiança baixa: ficaria em **Outros**.")

    ligado = banco.obter_config(servicos.CHAVE_USAR_IA) == "1"
    novo = st.toggle(
        "Usar a IA ao importar e ao reaplicar regras",
        value=ligado,
        disabled=not ia.treinado,
        help="Treine o modelo primeiro. O modelo vale enquanto o app estiver aberto.",
    )
    if novo != ligado:
        banco.salvar_config(servicos.CHAVE_USAR_IA, "1" if novo else "0")
        st.rerun()


def pagina() -> None:
    st.title("Categorias e regras")
    aba_regras, aba_ia = st.tabs(["📏 Regras", "🧠 IA"])
    with aba_regras:
        editor_de_regras()
    with aba_ia:
        painel_ia()
