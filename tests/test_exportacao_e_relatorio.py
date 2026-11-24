import io

import pandas as pd
import pytest

from plutus.core import exporters, report
from plutus.core.database import Banco
from plutus.core.demo import escrever_exemplos


def test_csv_padrao_brasileiro(df_simples: pd.DataFrame) -> None:
    texto = exporters.para_csv(df_simples).decode("utf-8-sig")
    linhas = texto.strip().splitlines()
    assert linhas[0] == "Data;Descrição;Categoria;Conta;Valor (R$)"
    assert linhas[1] == "05/09/2026;Salário;Salário;Teste;5000,00"
    assert len(linhas) == 8


def test_excel_tem_duas_abas(df_simples: pd.DataFrame) -> None:
    abas = pd.read_excel(io.BytesIO(exporters.para_excel(df_simples)), sheet_name=None)
    assert list(abas) == ["Lançamentos", "Resumo por categoria"]
    assert len(abas["Lançamentos"]) == 7
    resumo = abas["Resumo por categoria"].set_index("Categoria")["Total (R$)"]
    assert resumo["Mercado"] == -1000


def test_relatorio_pdf(banco_demo: Banco) -> None:
    df = banco_demo.listar_transacoes()
    pdf = report.gerar_relatorio_mensal(df, "2026-11", banco_demo.listar_orcamentos())
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 20_000  # tem gráficos dentro


def test_relatorio_sem_orcamentos(df_simples: pd.DataFrame) -> None:
    assert report.gerar_relatorio_mensal(df_simples, "2026-09").startswith(b"%PDF")


def test_relatorio_mes_vazio(df_simples: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="Não há lançamentos"):
        report.gerar_relatorio_mensal(df_simples, "2025-01")


def test_exemplos_sao_reproduziveis(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from plutus.core.demo import PASTA_EXEMPLOS

    for gerado in escrever_exemplos(tmp_path):
        assert gerado.read_bytes() == (PASTA_EXEMPLOS / gerado.name).read_bytes()
