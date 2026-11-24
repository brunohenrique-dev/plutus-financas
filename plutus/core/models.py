"""Modelos de dados validados com pydantic.

O pydantic confere os tipos e as regras (ex.: categoria não pode ser vazia)
no momento em que o objeto é criado. Assim, dado errado não chega ao banco.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, Field, field_validator

# Categorias padrão do Plutus. O usuário pode criar outras pelas regras.
CATEGORIAS_PADRAO = [
    "Alimentação",
    "Mercado",
    "Transporte",
    "Moradia",
    "Contas da casa",
    "Saúde",
    "Educação",
    "Lazer",
    "Assinaturas",
    "Compras",
    "Salário",
    "Renda extra",
    "Investimentos",
    "Transferências",
    "Outros",
]

CATEGORIA_PADRAO = "Outros"


class Origem(StrEnum):
    """De onde veio a categoria de um lançamento."""

    REGRA = "regra"  # uma regra de palavra-chave encontrou a categoria
    IA = "ia"  # o classificador de machine learning sugeriu
    MANUAL = "manual"  # o próprio usuário escolheu (vale como "verdade" para a IA)
    NENHUMA = "nenhuma"  # nada encontrou: ficou em "Outros"


class Transacao(BaseModel):
    """Um lançamento financeiro. Valor positivo = receita; negativo = despesa."""

    id: int | None = None
    data: date
    descricao: str = Field(min_length=1, max_length=200)
    valor: float
    categoria: str = CATEGORIA_PADRAO
    conta: str = "Manual"
    origem_categoria: Origem = Origem.NENHUMA
    hash_importacao: str | None = None

    @field_validator("descricao", "categoria", "conta")
    @classmethod
    def sem_espacos_sobrando(cls, valor: str) -> str:
        valor = " ".join(valor.split())
        if not valor:
            raise ValueError("não pode ficar vazio")
        return valor

    @field_validator("valor")
    @classmethod
    def valor_diferente_de_zero(cls, valor: float) -> float:
        if valor == 0:
            raise ValueError("o valor não pode ser zero")
        return round(valor, 2)

    @property
    def eh_receita(self) -> bool:
        return self.valor > 0


class Regra(BaseModel):
    """Regra de categorização: se a descrição contém a palavra, usa a categoria."""

    id: int | None = None
    palavra_chave: str = Field(min_length=2, max_length=60)
    categoria: str = Field(min_length=1, max_length=40)

    @field_validator("palavra_chave", "categoria")
    @classmethod
    def limpar(cls, valor: str) -> str:
        return " ".join(valor.split())


class Orcamento(BaseModel):
    """Limite mensal de gastos para uma categoria."""

    categoria: str = Field(min_length=1)
    limite: float = Field(gt=0)
