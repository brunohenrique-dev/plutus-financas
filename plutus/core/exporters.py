"""Exportação dos lançamentos para CSV e Excel."""

from __future__ import annotations

import io

import pandas as pd

COLUNAS_EXPORTACAO = {
    "data": "Data",
    "descricao": "Descrição",
    "categoria": "Categoria",
    "conta": "Conta",
    "valor": "Valor (R$)",
}


def preparar_tabela(df: pd.DataFrame) -> pd.DataFrame:
    """Seleciona e renomeia as colunas, com a data em dd/mm/aaaa."""
    tabela = df[list(COLUNAS_EXPORTACAO)].copy()
    tabela["data"] = tabela["data"].dt.strftime("%d/%m/%Y")
    return tabela.rename(columns=COLUNAS_EXPORTACAO)


def para_csv(df: pd.DataFrame) -> bytes:
    """CSV no padrão do Excel brasileiro: ';' e vírgula nos centavos.

    O "utf-8-sig" coloca uma marca no início do arquivo para o Excel
    reconhecer os acentos corretamente.
    """
    texto = preparar_tabela(df).to_csv(index=False, sep=";", decimal=",", float_format="%.2f")
    return texto.encode("utf-8-sig")


def para_excel(df: pd.DataFrame) -> bytes:
    """Planilha .xlsx com uma aba de lançamentos e outra de resumo por categoria."""
    buffer = io.BytesIO()
    tabela = preparar_tabela(df)
    totais = df.groupby("categoria")["valor"].sum().sort_values()
    resumo = pd.DataFrame({"Categoria": totais.index, "Total (R$)": totais.to_numpy()})
    with pd.ExcelWriter(buffer, engine="openpyxl") as planilha:
        tabela.to_excel(planilha, sheet_name="Lançamentos", index=False)
        resumo.to_excel(planilha, sheet_name="Resumo por categoria", index=False)
        for aba in planilha.sheets.values():
            aba.column_dimensions["B"].width = 42
            for coluna in "ACDE":
                aba.column_dimensions[coluna].width = 18
    return buffer.getvalue()
