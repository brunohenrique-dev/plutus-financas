"""Peças reutilizadas pelos testes (fixtures do pytest)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from plutus.core.database import Banco
from plutus.core.models import Origem, Transacao


@pytest.fixture
def banco(tmp_path: Path) -> Banco:
    """Um banco de dados novo, em uma pasta temporária, para cada teste."""
    return Banco(tmp_path / "teste.db")


@pytest.fixture
def banco_demo(banco: Banco) -> Banco:
    from plutus.core.servicos import carregar_demo

    carregar_demo(banco)
    return banco


def transacao(dia: str, descricao: str, valor: float, categoria: str = "Outros") -> Transacao:
    return Transacao(
        data=date.fromisoformat(dia),
        descricao=descricao,
        valor=valor,
        categoria=categoria,
        origem_categoria=Origem.MANUAL,
    )


@pytest.fixture
def df_simples() -> pd.DataFrame:
    """Tabela pequena com valores fáceis de conferir de cabeça."""
    linhas = [
        ("2026-09-05", "Salário", 5000.0, "Salário"),
        ("2026-09-10", "Mercado do bairro", -400.0, "Mercado"),
        ("2026-09-15", "iFood", -100.0, "Alimentação"),
        ("2026-10-05", "Salário", 5000.0, "Salário"),
        ("2026-10-08", "Mercado do bairro", -600.0, "Mercado"),
        ("2026-10-09", "Restaurante", -300.0, "Alimentação"),
        ("2026-10-20", "Cinema", -50.0, "Lazer"),
    ]
    df = pd.DataFrame(linhas, columns=["data", "descricao", "valor", "categoria"])
    df["data"] = pd.to_datetime(df["data"])
    df["conta"] = "Teste"
    return df
