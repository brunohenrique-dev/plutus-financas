"""Página de lançamentos: lista com filtros, edição de categoria e lançamento manual."""

from __future__ import annotations

from datetime import date

import streamlit as st
from pydantic import ValidationError

from plutus.core import analytics
from plutus.core.categorizer import CategorizadorPorRegras
from plutus.core.formatting import format_brl
from plutus.core.models import CATEGORIAS_PADRAO, Origem, Transacao
from plutus.ui import componentes, estado


def formulario_manual(categorias: list[str]) -> None:
    banco = estado.banco()
    with (
        st.expander("➕ Novo lançamento manual", expanded=banco.contar_transacoes() == 0),
        st.form("novo_lancamento", clear_on_submit=True),
    ):
        c1, c2, c3 = st.columns([1, 2, 1])
        tipo = c1.radio("Tipo", ["Despesa", "Receita"], horizontal=True)
        descricao = c2.text_input("Descrição", placeholder="ex.: Feira de domingo")
        valor = c3.number_input("Valor (R$)", min_value=0.0, step=10.0, format="%.2f")
        c4, c5, c6 = st.columns([1, 2, 1])
        data = c4.date_input("Data", date.today(), format="DD/MM/YYYY")
        categoria = c5.selectbox("Categoria", ["(automática pelas regras)", *categorias])
        conta = c6.text_input("Conta", value="Manual")
        if st.form_submit_button("Salvar lançamento", type="primary"):
            try:
                if categoria.startswith("("):
                    regras = CategorizadorPorRegras(banco.listar_regras())
                    escolhida = regras.categorizar(descricao)
                    origem = Origem.REGRA if escolhida else Origem.NENHUMA
                    categoria = escolhida or "Outros"
                else:
                    origem = Origem.MANUAL
                sinal = -1 if tipo == "Despesa" else 1
                banco.adicionar_transacao(
                    Transacao(
                        data=data,
                        descricao=descricao,
                        valor=sinal * valor,
                        categoria=categoria,
                        conta=conta,
                        origem_categoria=origem,
                    )
                )
                st.toast(f"{tipo} de {format_brl(valor)} salva em {categoria}.", icon="✅")
                st.rerun()
            except ValidationError as erro:
                campos = {"descricao": "Descrição", "valor": "Valor", "conta": "Conta"}
                for e in erro.errors():
                    campo = campos.get(str(e["loc"][0]), str(e["loc"][0]))
                    st.error(f"{campo}: {e['msg']}")


def pagina() -> None:
    banco = estado.banco()
    st.title("Lançamentos")
    df = banco.listar_transacoes()
    categorias = sorted(
        set(CATEGORIAS_PADRAO) | set(df["categoria"]) | {r.categoria for r in banco.listar_regras()}
    )
    formulario_manual(categorias)
    if df.empty:
        st.info("Ainda não há lançamentos. Importe um extrato ou crie um lançamento manual.")
        return

    filtrado = componentes.filtros(df, "lancamentos", mostrar_tipo=True)
    r = analytics.resumo(filtrado)
    st.caption(
        f"{r.quantidade} lançamentos · receitas {format_brl(r.receitas)} · "
        f"despesas {format_brl(r.despesas)} · saldo {format_brl(r.saldo)}"
    )

    # Tabela editável: só a categoria e a caixa "Excluir" podem ser alteradas.
    tabela = filtrado.sort_values("data", ascending=False).copy()
    tabela["valor_txt"] = tabela["valor"].map(format_brl)
    tabela["origem_txt"] = tabela["origem_categoria"].map(componentes.ROTULOS_ORIGEM)
    tabela["excluir"] = False
    editada = st.data_editor(
        tabela[
            ["id", "data", "descricao", "valor_txt", "categoria", "conta", "origem_txt", "excluir"]
        ],
        hide_index=True,
        width="stretch",
        height=520,
        disabled=["id", "data", "descricao", "valor_txt", "conta", "origem_txt"],
        column_config={
            "id": None,  # escondida
            "data": st.column_config.DateColumn("Data", format="DD/MM/YYYY"),
            "descricao": st.column_config.TextColumn("Descrição", width="large"),
            "valor_txt": st.column_config.TextColumn("Valor"),
            "categoria": st.column_config.SelectboxColumn(
                "Categoria", options=categorias, required=True
            ),
            "conta": "Conta",
            "origem_txt": st.column_config.TextColumn(
                "Categorizado por", help="Regra, IA ou Manual (você escolheu)"
            ),
            "excluir": st.column_config.CheckboxColumn("Excluir?"),
        },
        key="editor_lancamentos",
    )

    original = tabela.set_index("id")["categoria"]
    novas = editada.set_index("id")["categoria"]
    alteradas = novas[novas != original]
    marcadas = editada.loc[editada["excluir"], "id"].tolist()

    c1, c2, _ = st.columns([1, 1, 3])
    if c1.button(f"Salvar categorias ({len(alteradas)})", disabled=alteradas.empty, type="primary"):
        for id_, categoria in alteradas.items():
            banco.atualizar_categoria(int(str(id_)), str(categoria), Origem.MANUAL)
        st.toast(f"{len(alteradas)} categorias atualizadas. A IA vai aprender com elas!")
        st.rerun()
    if c2.button(f"Excluir marcados ({len(marcadas)})", disabled=not marcadas):
        banco.excluir_transacoes(marcadas)
        st.toast(f"{len(marcadas)} lançamentos excluídos.")
        st.rerun()
