"""Orçamentos mensais por categoria e alertas de 80% e 100%."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

import pandas as pd

from plutus.core.formatting import format_brl, format_percent
from plutus.core.models import Orcamento

LIMITE_ATENCAO = 0.8  # a partir de 80% do orçamento, avisamos
LIMITE_ESTOURO = 1.0  # a partir de 100%, o orçamento estourou


class Nivel(StrEnum):
    OK = "ok"
    ATENCAO = "atencao"
    ESTOURADO = "estourado"


@dataclass
class SituacaoOrcamento:
    categoria: str
    limite: float
    gasto: float

    @property
    def percentual(self) -> float:
        return self.gasto / self.limite

    @property
    def restante(self) -> float:
        return self.limite - self.gasto

    @property
    def nivel(self) -> Nivel:
        if self.percentual >= LIMITE_ESTOURO:
            return Nivel.ESTOURADO
        if self.percentual >= LIMITE_ATENCAO:
            return Nivel.ATENCAO
        return Nivel.OK

    def mensagem(self) -> str:
        if self.nivel is Nivel.ESTOURADO:
            return (
                f"{self.categoria}: orçamento estourado! Gasto de {format_brl(self.gasto)} "
                f"({format_percent(self.percentual)} do limite de {format_brl(self.limite)})."
            )
        if self.nivel is Nivel.ATENCAO:
            return (
                f"{self.categoria}: atenção, já foram {format_percent(self.percentual)} "
                f"do orçamento. Restam {format_brl(self.restante)}."
            )
        return f"{self.categoria}: dentro do orçamento ({format_percent(self.percentual)})."


def situacao_do_mes(
    df: pd.DataFrame, orcamentos: list[Orcamento], mes: str
) -> list[SituacaoOrcamento]:
    """Calcula quanto foi gasto em cada categoria com orçamento no ``mes``.

    ``mes`` usa o formato '2026-11'. O resultado vem do mais crítico
    (maior percentual) para o menos crítico.
    """
    do_mes = df[(df["data"].dt.strftime("%Y-%m") == mes) & (df["valor"] < 0)]
    gastos = (-do_mes.groupby("categoria")["valor"].sum()).to_dict()
    situacoes = [
        SituacaoOrcamento(o.categoria, o.limite, round(float(gastos.get(o.categoria, 0.0)), 2))
        for o in orcamentos
    ]
    return sorted(situacoes, key=lambda s: s.percentual, reverse=True)


def alertas(situacoes: list[SituacaoOrcamento]) -> list[SituacaoOrcamento]:
    """Só os orçamentos que passaram de 80%."""
    return [s for s in situacoes if s.nivel is not Nivel.OK]
