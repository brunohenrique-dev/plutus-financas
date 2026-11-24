"""Página de importação de extratos CSV com mapeamento de colunas."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from plutus.core import servicos
from plutus.core.demo import ARQUIVOS, PASTA_EXEMPLOS
from plutus.core.importer import (
    MAPEAMENTOS_PRONTOS,
    Mapeamento,
    detectar_mapeamento,
    ler_csv,
    ler_tabela,
)
from plutus.ui import componentes, estado

FORMATOS_DATA = {
    "dd/mm/aaaa": "%d/%m/%Y",
    "aaaa-mm-dd": "%Y-%m-%d",
    "dd-mm-aaaa": "%d-%m-%Y",
    "dd/mm/aa": "%d/%m/%y",
}
PERSONALIZADO = "personalizado"


def mapeamento_personalizado(conteudo: bytes) -> Mapeamento | None:
    """Formulário para o usuário dizer qual coluna é qual."""
    c1, c2 = st.columns(2)
    separador = c1.selectbox(
        "Separador de colunas",
        [";", ",", "\t"],
        format_func=lambda s: {"\t": "Tabulação"}.get(s, f"'{s}'"),
    )
    decimal = c2.selectbox(
        "Separador dos centavos",
        [",", "."],
        format_func=lambda s: "vírgula (1.234,56)" if s == "," else "ponto (1234.56)",
    )
    try:
        colunas = list(ler_tabela(conteudo, separador, "latin-1").columns)
    except (pd.errors.ParserError, pd.errors.EmptyDataError):
        st.error("Não consegui ler o arquivo com esse separador.")
        return None
    if len(colunas) < 3:
        st.warning("Encontrei menos de 3 colunas. Experimente outro separador.")
        return None
    c1, c2, c3 = st.columns(3)
    coluna_data = c1.selectbox("Coluna da data", colunas)
    coluna_descricao = c2.selectbox("Coluna da descrição", colunas, index=min(1, len(colunas) - 1))
    coluna_valor = c3.selectbox("Coluna do valor", colunas, index=min(2, len(colunas) - 1))
    c1, c2 = st.columns(2)
    formato = c1.selectbox("Formato da data", list(FORMATOS_DATA))
    inverter = c2.checkbox("Compras aparecem como valor positivo (fatura de cartão)")
    return Mapeamento(
        nome="Personalizado",
        separador=separador,
        encoding="latin-1",
        coluna_data=coluna_data,
        coluna_descricao=coluna_descricao,
        coluna_valor=coluna_valor,
        formato_data=FORMATOS_DATA[formato],
        decimal=decimal,
        inverter_sinal=inverter,
    )


def pagina() -> None:
    banco = estado.banco()
    st.title("Importar extrato")
    st.write(
        "Envie o extrato do banco em **CSV**. O Plutus reconhece alguns formatos comuns "
        "e, para os outros, você mostra qual coluna é a data, a descrição e o valor."
    )

    origem = st.radio(
        "De onde vem o arquivo?",
        ["Enviar do meu computador", "Usar um arquivo de exemplo"],
        horizontal=True,
    )
    conteudo: bytes | None = None
    nome_conta = ""
    if origem.startswith("Enviar"):
        arquivo = st.file_uploader("Arquivo CSV", type=["csv", "txt"])
        if arquivo is not None:
            conteudo = arquivo.getvalue()
    else:
        chave = st.selectbox(
            "Exemplo (dados fictícios)",
            list(ARQUIVOS),
            format_func=lambda c: MAPEAMENTOS_PRONTOS[c].nome,
        )
        conteudo = (PASTA_EXEMPLOS / ARQUIVOS[chave][0]).read_bytes()
        nome_conta = ARQUIVOS[chave][1]
    if conteudo is None:
        return

    detectado = detectar_mapeamento(conteudo)
    opcoes = [*MAPEAMENTOS_PRONTOS, PERSONALIZADO]
    if detectado:
        st.success(f"Formato reconhecido: **{MAPEAMENTOS_PRONTOS[detectado].nome}**", icon="🔎")
    else:
        st.info("Não reconheci o formato. Escolha as colunas abaixo.", icon="🧭")
    escolha = st.selectbox(
        "Formato do arquivo",
        opcoes,
        index=opcoes.index(detectado or PERSONALIZADO),
        format_func=lambda c: (
            "Personalizado (escolher colunas)"
            if c == PERSONALIZADO
            else MAPEAMENTOS_PRONTOS[c].nome
        ),
    )
    mapeamento = (
        mapeamento_personalizado(conteudo)
        if escolha == PERSONALIZADO
        else MAPEAMENTOS_PRONTOS[escolha]
    )
    if mapeamento is None:
        return
    conta = st.text_input(
        "Nome da conta",
        value=nome_conta or "Minha conta",
        help="Ajuda a separar os lançamentos de cada banco ou cartão.",
    )

    # Pré-visualização: lê o arquivo sem gravar nada.
    categorizar = servicos.criar_categorizador(banco, estado.ia())
    previa = ler_csv(conteudo, mapeamento, conta, categorizar)
    for erro in previa.erros[:5]:
        st.error(erro)
    if len(previa.erros) > 5:
        st.error(f"... e mais {len(previa.erros) - 5} linhas com problema.")
    if not previa.transacoes:
        return

    st.subheader(f"Pré-visualização · {len(previa.transacoes)} lançamentos")
    if previa.ignoradas:
        st.caption(f"{previa.ignoradas} linhas de saldo/pagamento de fatura serão ignoradas.")
    # mode="json" transforma datas e enums em texto simples.
    tabela = pd.DataFrame([t.model_dump(mode="json") for t in previa.transacoes])
    tabela["data"] = pd.to_datetime(tabela["data"])
    st.dataframe(
        componentes.tabela_para_exibir(
            tabela[["data", "descricao", "valor", "categoria", "origem_categoria"]]
        ).head(12),
        hide_index=True,
        width="stretch",
    )

    if st.button("Importar lançamentos", type="primary", icon="📥"):
        _leitura, inseridos, duplicados = servicos.importar_csv(
            banco, conteudo, mapeamento, conta, estado.ia()
        )
        mensagem = f"{inseridos} lançamentos importados."
        if duplicados:
            mensagem += f" {duplicados} já existiam e foram ignorados."
        st.success(mensagem, icon="✅")
