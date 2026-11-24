"""Leitura de extratos bancários em CSV com mapeamento de colunas.

Cada banco exporta o CSV de um jeito: separador ";" ou ",", centavos com
vírgula ou ponto, datas em dd/mm/aaaa ou aaaa-mm-dd... O ``Mapeamento``
descreve esse "jeito" e o importador converte tudo para ``Transacao``.
"""

from __future__ import annotations

import hashlib
import io
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import BinaryIO

import pandas as pd
from pydantic import BaseModel, ValidationError

from plutus.core.formatting import normalize_text, parse_brl_number
from plutus.core.models import CATEGORIA_PADRAO, Origem, Transacao


class Mapeamento(BaseModel):
    """Diz ao importador onde está cada informação no CSV."""

    nome: str
    separador: str = ","
    encoding: str = "utf-8"
    coluna_data: str
    formato_data: str = "%d/%m/%Y"
    coluna_descricao: str
    coluna_valor: str
    decimal: str = ","  # "," para 1.234,56 e "." para 1234.56
    inverter_sinal: bool = False  # faturas de cartão mostram compras como positivas
    ignorar_se_contem: list[str] = []  # ex.: linhas de "SALDO DO DIA"


# Formatos de exemplo comuns em bancos brasileiros (os dados são fictícios).
MAPEAMENTOS_PRONTOS: dict[str, Mapeamento] = {
    "conta_digital": Mapeamento(
        nome="Conta digital (estilo Nubank)",
        separador=",",
        coluna_data="Data",
        coluna_descricao="Descrição",
        coluna_valor="Valor",
        decimal=".",
    ),
    "banco_tradicional": Mapeamento(
        nome="Banco tradicional (estilo Itaú/Bradesco)",
        separador=";",
        encoding="latin-1",
        coluna_data="data",
        coluna_descricao="lançamento",
        coluna_valor="valor (R$)",
        decimal=",",
        ignorar_se_contem=["saldo do dia", "saldo anterior", "saldo total"],
    ),
    "fatura_cartao": Mapeamento(
        nome="Fatura de cartão de crédito",
        separador=",",
        coluna_data="date",
        formato_data="%Y-%m-%d",
        coluna_descricao="title",
        coluna_valor="amount",
        decimal=".",
        inverter_sinal=True,
        ignorar_se_contem=["pagamento recebido"],
    ),
}


@dataclass
class ResultadoLeitura:
    transacoes: list[Transacao] = field(default_factory=list)
    erros: list[str] = field(default_factory=list)  # mensagens "Linha 5: motivo"
    ignoradas: int = 0


# Função que recebe a descrição e devolve (categoria, origem).
Categorizar = Callable[[str], tuple[str, Origem]]


def _sem_categoria(_descricao: str) -> tuple[str, Origem]:
    return CATEGORIA_PADRAO, Origem.NENHUMA


def ler_bytes(arquivo: bytes | BinaryIO) -> bytes:
    return arquivo if isinstance(arquivo, bytes) else arquivo.read()


def ler_tabela(conteudo: bytes, separador: str, encoding: str) -> pd.DataFrame:
    """Lê o CSV como texto puro (sem o pandas "adivinhar" tipos).

    Tenta UTF-8 primeiro; se falhar, usa o ``encoding`` do mapeamento
    (muitos bancos ainda exportam em latin-1).
    """
    try:
        texto = conteudo.decode("utf-8")
    except UnicodeDecodeError:
        texto = conteudo.decode(encoding, errors="replace")
    texto = texto.lstrip("\ufeff")
    return pd.read_csv(io.StringIO(texto), sep=separador, dtype=str, keep_default_na=False)


def detectar_mapeamento(conteudo: bytes) -> str | None:
    """Tenta descobrir qual formato pronto combina com o cabeçalho do arquivo."""
    for chave, mapa in MAPEAMENTOS_PRONTOS.items():
        try:
            colunas = set(ler_tabela(conteudo, mapa.separador, mapa.encoding).columns)
        except (pd.errors.ParserError, UnicodeDecodeError, pd.errors.EmptyDataError):
            continue
        if {mapa.coluna_data, mapa.coluna_descricao, mapa.coluna_valor} <= colunas:
            return chave
    return None


def gerar_hash(conta: str, data: str, descricao: str, valor: float, ocorrencia: int) -> str:
    """Identificador único do lançamento, para não importar duas vezes.

    ``ocorrencia`` diferencia dois lançamentos idênticos no mesmo arquivo
    (ex.: dois cafés de R$ 8,00 no mesmo dia).
    """
    chave = f"{conta}|{data}|{normalize_text(descricao)}|{valor:.2f}|{ocorrencia}"
    return hashlib.sha1(chave.encode()).hexdigest()


def ler_csv(
    arquivo: bytes | BinaryIO,
    mapeamento: Mapeamento,
    conta: str,
    categorizar: Categorizar = _sem_categoria,
) -> ResultadoLeitura:
    """Converte um CSV de extrato em uma lista de ``Transacao``."""
    resultado = ResultadoLeitura()
    tabela = ler_tabela(ler_bytes(arquivo), mapeamento.separador, mapeamento.encoding)

    faltando = {mapeamento.coluna_data, mapeamento.coluna_descricao, mapeamento.coluna_valor} - set(
        tabela.columns
    )
    if faltando:
        resultado.erros.append(f"Colunas não encontradas no arquivo: {', '.join(sorted(faltando))}")
        return resultado

    ignorar = [normalize_text(t) for t in mapeamento.ignorar_se_contem]
    ocorrencias: Counter[tuple[str, str, float]] = Counter()

    # enumerate começa em 2 porque a linha 1 do arquivo é o cabeçalho.
    for numero_linha, linha in enumerate(tabela.to_dict("records"), start=2):
        descricao = str(linha[mapeamento.coluna_descricao]).strip()
        if not descricao or any(t in normalize_text(descricao) for t in ignorar):
            resultado.ignoradas += 1
            continue
        try:
            data = datetime.strptime(
                str(linha[mapeamento.coluna_data]).strip(), mapeamento.formato_data
            ).date()
            valor = parse_brl_number(str(linha[mapeamento.coluna_valor]), mapeamento.decimal)
            if mapeamento.inverter_sinal:
                valor = -valor
            chave = (data.isoformat(), normalize_text(descricao), round(valor, 2))
            ocorrencias[chave] += 1
            categoria, origem = categorizar(descricao)
            resultado.transacoes.append(
                Transacao(
                    data=data,
                    descricao=descricao,
                    valor=valor,
                    categoria=categoria,
                    conta=conta,
                    origem_categoria=origem,
                    hash_importacao=gerar_hash(
                        conta, chave[0], descricao, valor, ocorrencias[chave]
                    ),
                )
            )
        except (ValueError, ValidationError) as erro:
            motivo = erro.errors()[0]["msg"] if isinstance(erro, ValidationError) else str(erro)
            resultado.erros.append(f"Linha {numero_linha}: {motivo}")
    return resultado
