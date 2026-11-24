"""Categorização automática por regras de palavra-chave.

Ideia simples e transparente: se a descrição do lançamento contém
"uber", a categoria é "Transporte". O usuário pode editar as regras.
Quando várias regras combinam, vence a palavra-chave mais longa
(mais específica). Ex.: "uber eats" (Alimentação) ganha de "uber" (Transporte).
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from plutus.core.formatting import normalize_text
from plutus.core.models import CATEGORIA_PADRAO, Regra

# Regras que vêm prontas na primeira vez que o Plutus é aberto.
REGRAS_PADRAO: dict[str, list[str]] = {
    "Alimentação": [
        "ifood",
        "uber eats",
        "rappi",
        "restaurante",
        "lanchonete",
        "padaria",
        "pizzaria",
        "hamburgueria",
        "cafeteria",
        "acai",
        "sushi",
        "churrascaria",
    ],
    "Mercado": [
        "supermercado",
        "mercado",
        "hortifruti",
        "atacadao",
        "assai",
        "acougue",
        "sacolao",
        "emporio",
    ],
    "Transporte": [
        "uber",
        "99app",
        "99 pop",
        "posto",
        "combustivel",
        "estacionamento",
        "metro",
        "onibus",
        "pedagio",
        "bilhete unico",
    ],
    "Moradia": ["aluguel", "condominio", "iptu"],
    "Contas da casa": [
        "energia",
        "luz",
        "agua",
        "saneamento",
        "gas",
        "internet",
        "telefonia",
        "celular",
        "fibra",
    ],
    "Saúde": [
        "farmacia",
        "drogaria",
        "clinica",
        "consulta",
        "laboratorio",
        "plano de saude",
        "dentista",
        "academia",
    ],
    "Educação": ["curso", "faculdade", "livraria", "escola", "udemy", "alura", "mensalidade"],
    "Lazer": ["cinema", "show", "ingresso", "teatro", "bar", "viagem", "hotel", "parque"],
    "Assinaturas": [
        "netflix",
        "spotify",
        "prime video",
        "disney",
        "youtube premium",
        "streaming",
        "icloud",
        "google one",
    ],
    "Compras": ["loja", "magazine", "shopping", "roupas", "calcados", "eletronicos", "marketplace"],
    "Salário": ["salario", "pagamento empresa", "folha de pagamento", "proventos"],
    "Renda extra": ["freela", "freelance", "venda", "reembolso", "cashback"],
    "Investimentos": ["aplicacao", "tesouro", "cdb", "corretora", "rendimento"],
    "Transferências": ["pix enviado", "pix recebido", "transferencia", "ted", "doc"],
}


def regras_padrao() -> list[Regra]:
    """Devolve a lista de regras padrão já como objetos ``Regra``."""
    return [
        Regra(palavra_chave=palavra, categoria=categoria)
        for categoria, palavras in REGRAS_PADRAO.items()
        for palavra in palavras
    ]


class CategorizadorPorRegras:
    """Aplica regras de palavra-chave a descrições de lançamentos."""

    def __init__(self, regras: Iterable[Regra]) -> None:
        # Guardamos as palavras já normalizadas (sem acento, minúsculas)
        # e ordenadas da mais longa para a mais curta.
        pares = [(normalize_text(r.palavra_chave), r.categoria) for r in regras]
        pares.sort(key=lambda par: len(par[0]), reverse=True)
        # \b significa "borda de palavra": a regra "bar" pega "Bar do Zé",
        # mas não pega "Barbearia".
        self._regras = [(re.compile(rf"\b{re.escape(p)}\b"), c) for p, c in pares]

    def categorizar(self, descricao: str) -> str | None:
        """Devolve a categoria da primeira regra que combinar, ou ``None``."""
        texto = normalize_text(descricao)
        for padrao, categoria in self._regras:
            if padrao.search(texto):
                return categoria
        return None

    def categorizar_ou_padrao(self, descricao: str) -> str:
        return self.categorizar(descricao) or CATEGORIA_PADRAO
