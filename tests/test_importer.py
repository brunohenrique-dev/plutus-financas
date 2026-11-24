from datetime import date

import pytest

from plutus.core.demo import ARQUIVOS, PASTA_EXEMPLOS
from plutus.core.importer import (
    MAPEAMENTOS_PRONTOS,
    Mapeamento,
    detectar_mapeamento,
    gerar_hash,
    ler_csv,
)
from plutus.core.models import Origem


@pytest.mark.parametrize("chave", list(ARQUIVOS))
def test_detecta_os_tres_exemplos(chave: str) -> None:
    conteudo = (PASTA_EXEMPLOS / ARQUIVOS[chave][0]).read_bytes()
    assert detectar_mapeamento(conteudo) == chave


@pytest.mark.parametrize("chave", list(ARQUIVOS))
def test_le_os_tres_exemplos_sem_erros(chave: str) -> None:
    conteudo = (PASTA_EXEMPLOS / ARQUIVOS[chave][0]).read_bytes()
    resultado = ler_csv(conteudo, MAPEAMENTOS_PRONTOS[chave], "Conta")
    assert resultado.erros == []
    assert len(resultado.transacoes) > 30
    assert all(t.conta == "Conta" for t in resultado.transacoes)


def test_formato_brasileiro_com_ponto_e_virgula() -> None:
    csv = (
        "data;lançamento;ag./origem;valor (R$);saldos (R$)\n"
        "01/11/2026;SALDO ANTERIOR;0001;;1.000,00\n"
        "05/11/2026;ALUGUEL;0001;-1.650,00;-650,00\n"
        "06/11/2026;PIX RECEBIDO;0001;2.000,50;1.350,50\n"
    ).encode("latin-1")
    resultado = ler_csv(csv, MAPEAMENTOS_PRONTOS["banco_tradicional"], "Banco")
    assert resultado.ignoradas == 1
    assert [t.valor for t in resultado.transacoes] == [-1650.0, 2000.5]
    assert resultado.transacoes[0].data == date(2026, 11, 5)


def test_fatura_inverte_sinal_e_ignora_pagamento() -> None:
    csv = b"date,title,amount\n2026-11-02,Pagamento recebido,-900.00\n2026-11-03,Netflix,44.90\n"
    resultado = ler_csv(csv, MAPEAMENTOS_PRONTOS["fatura_cartao"], "Cartão")
    assert len(resultado.transacoes) == 1
    assert resultado.transacoes[0].valor == -44.90


def test_utf8_com_bom_no_formato_latin1() -> None:
    csv = "\ufeffdata;lançamento;valor (R$)\n05/11/2026;Café;-8,00\n".encode()
    resultado = ler_csv(csv, MAPEAMENTOS_PRONTOS["banco_tradicional"], "Banco")
    assert resultado.transacoes[0].descricao == "Café"


def test_mapeamento_personalizado_e_categorizacao() -> None:
    mapa = Mapeamento(
        nome="Meu banco",
        separador="|",
        coluna_data="Quando",
        coluna_descricao="O quê",
        coluna_valor="Quanto",
        formato_data="%d-%m-%Y",
    )
    csv = "Quando|O quê|Quanto\n01-10-2026|Uber|-20,00\n".encode()
    resultado = ler_csv(csv, mapa, "X", lambda d: ("Transporte", Origem.REGRA))
    t = resultado.transacoes[0]
    assert (t.categoria, t.origem_categoria, t.valor) == ("Transporte", Origem.REGRA, -20.0)


def test_colunas_faltando() -> None:
    resultado = ler_csv(b"a,b\n1,2\n", MAPEAMENTOS_PRONTOS["conta_digital"], "X")
    assert resultado.transacoes == []
    assert "Colunas não encontradas" in resultado.erros[0]


def test_linhas_com_problema_viram_mensagens() -> None:
    csv = (
        "Data,Valor,Identificador,Descrição\n"
        "31/02/2026,-10.00,1,Data impossível\n"
        "01/03/2026,abc,2,Valor inválido\n"
        "01/03/2026,0.00,3,Valor zero\n"
        "02/03/2026,-5.00,4,Tudo certo\n"
    ).encode()
    resultado = ler_csv(csv, MAPEAMENTOS_PRONTOS["conta_digital"], "X")
    assert len(resultado.transacoes) == 1
    assert [e.split(":")[0] for e in resultado.erros] == ["Linha 2", "Linha 3", "Linha 4"]


def test_lancamentos_identicos_no_mesmo_arquivo_tem_hash_diferente() -> None:
    csv = (
        "Data,Valor,Identificador,Descrição\n02/03/2026,-8.00,1,Café\n02/03/2026,-8.00,2,Café\n"
    ).encode()
    resultado = ler_csv(csv, MAPEAMENTOS_PRONTOS["conta_digital"], "X")
    hashes = {t.hash_importacao for t in resultado.transacoes}
    assert len(hashes) == 2


def test_hash_ignora_acentos_e_caixa() -> None:
    assert gerar_hash("C", "2026-01-01", "CAFÉ", -8, 1) == gerar_hash(
        "C", "2026-01-01", "café", -8, 1
    )


def test_arquivo_desconhecido() -> None:
    assert detectar_mapeamento(b"coluna1;coluna2\n1;2\n") is None
    assert detectar_mapeamento(b"") is None
