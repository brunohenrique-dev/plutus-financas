"""Funções de formatação no padrão brasileiro (R$ 1.234,56 e dd/mm/aaaa)."""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime

MESES = [
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
]


def format_brl(valor: float, com_sinal: bool = False) -> str:
    """Formata um número como moeda brasileira.

    >>> format_brl(1234.5)
    'R$ 1.234,50'
    >>> format_brl(-80)
    '-R$ 80,00'
    """
    sinal = "-" if valor < 0 else ("+" if com_sinal and valor > 0 else "")
    # Formatamos no padrão americano (1,234.50) e depois trocamos os separadores.
    texto = f"{abs(valor):,.2f}"
    texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sinal}R$ {texto}"


def format_date(valor: date | datetime) -> str:
    """Formata uma data como dd/mm/aaaa."""
    return valor.strftime("%d/%m/%Y")


def format_month(mes: str) -> str:
    """Transforma '2026-11' em 'novembro/2026'."""
    ano, numero = mes.split("-")
    return f"{MESES[int(numero) - 1]}/{ano}"


def format_percent(valor: float) -> str:
    """Formata 0.853 como '85,3%'."""
    return f"{valor * 100:.1f}%".replace(".", ",")


def parse_brl_number(texto: str | float | int, decimal: str = ",") -> float:
    """Converte textos como '1.234,56', '-R$ 80,00' ou '1234.56' em float.

    ``decimal`` indica qual caractere separa os centavos no arquivo
    (',' nos bancos brasileiros, '.' em alguns extratos).
    """
    if isinstance(texto, int | float):
        return float(texto)
    limpo = texto.strip().replace("R$", "").replace(" ", "").replace("\u00a0", "")
    negativo = limpo.startswith("-") or (limpo.startswith("(") and limpo.endswith(")"))
    limpo = limpo.strip("-+()")
    if decimal == ",":  # 1.234,56 -> 1234.56
        limpo = limpo.replace(".", "").replace(",", ".")
    else:  # 1,234.56 -> 1234.56
        limpo = limpo.replace(",", "")
    if not re.fullmatch(r"\d+(\.\d+)?", limpo):
        raise ValueError(f"Valor inválido: {texto!r}")
    numero = float(limpo)
    return -numero if negativo else numero


def normalize_text(texto: str) -> str:
    """Deixa o texto minúsculo e sem acentos, para comparar palavras-chave.

    >>> normalize_text("Pão de Açúcar")
    'pao de acucar'
    """
    sem_acento = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sem_acento.lower()).strip()
