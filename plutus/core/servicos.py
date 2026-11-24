"""Casos de uso do Plutus: junta banco de dados, importador, regras e IA.

A interface (Streamlit) chama estas funções. Elas não sabem nada sobre
botões ou telas, então também são testadas com o pytest.
"""

from __future__ import annotations

from typing import BinaryIO

import pandas as pd

from plutus.core.categorizer import CategorizadorPorRegras
from plutus.core.database import Banco
from plutus.core.demo import ARQUIVOS, CATEGORIAS_MANUAIS_DEMO, PASTA_EXEMPLOS
from plutus.core.formatting import normalize_text
from plutus.core.importer import (
    MAPEAMENTOS_PRONTOS,
    Categorizar,
    Mapeamento,
    ResultadoLeitura,
    ler_csv,
)
from plutus.core.ml import ClassificadorIA, ResultadoTreino
from plutus.core.models import CATEGORIA_PADRAO, Orcamento, Origem

CHAVE_USAR_IA = "usar_ia"

# Orçamentos de exemplo carregados junto com os dados de demonstração.
ORCAMENTOS_DEMO = {
    "Alimentação": 450.0,
    "Mercado": 900.0,
    "Transporte": 350.0,
    "Compras": 600.0,
    "Lazer": 150.0,
    "Assinaturas": 80.0,
    "Contas da casa": 550.0,
}


def criar_categorizador(banco: Banco, ia: ClassificadorIA | None = None) -> Categorizar:
    """Monta a função que decide a categoria: regras primeiro, IA depois."""
    regras = CategorizadorPorRegras(banco.listar_regras())
    usar_ia = ia is not None and ia.treinado and banco.obter_config(CHAVE_USAR_IA) == "1"

    def categorizar(descricao: str) -> tuple[str, Origem]:
        categoria = regras.categorizar(descricao)
        if categoria:
            return categoria, Origem.REGRA
        if usar_ia and ia is not None:
            sugestao = ia.sugerir(descricao)
            if sugestao:
                return sugestao.categoria, Origem.IA
        return CATEGORIA_PADRAO, Origem.NENHUMA

    return categorizar


def importar_csv(
    banco: Banco,
    arquivo: bytes | BinaryIO,
    mapeamento: Mapeamento,
    conta: str,
    ia: ClassificadorIA | None = None,
) -> tuple[ResultadoLeitura, int, int]:
    """Lê o CSV, categoriza e grava. Devolve (leitura, inseridos, duplicados)."""
    leitura = ler_csv(arquivo, mapeamento, conta, criar_categorizador(banco, ia))
    inseridos, duplicados = banco.adicionar_transacoes(leitura.transacoes)
    return leitura, inseridos, duplicados


def recategorizar(banco: Banco, ia: ClassificadorIA | None = None) -> int:
    """Reaplica regras (e IA) a tudo que NÃO foi categorizado à mão.

    Útil depois de editar as regras. Devolve quantos lançamentos mudaram.
    """
    categorizar = criar_categorizador(banco, ia)
    df = banco.listar_transacoes()
    mudou = 0
    automaticos = df[df["origem_categoria"] != Origem.MANUAL.value]
    for id_, descricao, atual, origem_atual in zip(
        automaticos["id"].tolist(),
        automaticos["descricao"].tolist(),
        automaticos["categoria"].tolist(),
        automaticos["origem_categoria"].tolist(),
        strict=True,
    ):
        categoria, origem = categorizar(descricao)
        if categoria != atual or origem.value != origem_atual:
            banco.atualizar_categoria(int(id_), categoria, origem)
            mudou += 1
    return mudou


def dados_de_treino(df: pd.DataFrame) -> pd.DataFrame:
    """Lançamentos "confiáveis" para treinar a IA: categorizados à mão ou por regra."""
    confiaveis = df["origem_categoria"].isin([Origem.MANUAL.value, Origem.REGRA.value])
    return df[confiaveis & (df["categoria"] != CATEGORIA_PADRAO)]


def treinar_ia(banco: Banco, ia: ClassificadorIA) -> ResultadoTreino:
    treino = dados_de_treino(banco.listar_transacoes())
    return ia.treinar(list(treino["descricao"]), list(treino["categoria"]))


def carregar_demo(banco: Banco) -> int:
    """Importa os 3 extratos de exemplo, categoriza alguns à mão e cria orçamentos."""
    total = 0
    for chave, (arquivo, conta) in ARQUIVOS.items():
        caminho = PASTA_EXEMPLOS / arquivo
        _leitura, inseridos, _dup = importar_csv(
            banco, caminho.read_bytes(), MAPEAMENTOS_PRONTOS[chave], conta
        )
        total += inseridos

    # Simula o usuário corrigindo algumas categorias manualmente.
    df = banco.listar_transacoes()
    sem_categoria = df[df["categoria"] == CATEGORIA_PADRAO]
    for id_, descricao in zip(
        sem_categoria["id"].tolist(), sem_categoria["descricao"].tolist(), strict=True
    ):
        texto = normalize_text(descricao)
        for palavra, categoria in CATEGORIAS_MANUAIS_DEMO.items():
            if palavra in texto:
                banco.atualizar_categoria(int(id_), categoria, Origem.MANUAL)
                break

    for categoria, limite in ORCAMENTOS_DEMO.items():
        banco.salvar_orcamento(Orcamento(categoria=categoria, limite=limite))
    return total
