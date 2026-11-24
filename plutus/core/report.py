"""Relatório mensal em PDF (fpdf2) com gráficos (matplotlib).

O matplotlib desenha os gráficos como imagens PNG em memória e o fpdf2
monta as páginas do PDF com textos, tabelas e essas imagens.
"""

from __future__ import annotations

import io
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # modo sem janela: só gera imagens

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from fpdf import FPDF  # noqa: E402

from plutus.core import analytics, budgets  # noqa: E402
from plutus.core.formatting import (  # noqa: E402
    format_brl,
    format_date,
    format_month,
    format_percent,
)
from plutus.core.models import Orcamento  # noqa: E402

ROXO = (124, 58, 237)
CINZA = (100, 116, 139)
CORES_GRAFICO = [
    "#7c3aed",
    "#0ea5e9",
    "#f59e0b",
    "#10b981",
    "#ef4444",
    "#ec4899",
    "#6366f1",
    "#14b8a6",
    "#84cc16",
    "#f97316",
    "#a855f7",
    "#64748b",
]

# Usamos a fonte DejaVu que vem junto com o matplotlib: ela tem todos os acentos.
PASTA_FONTES = Path(matplotlib.get_data_path()) / "fonts" / "ttf"


def _grafico_png(figura: plt.Figure) -> io.BytesIO:
    buffer = io.BytesIO()
    figura.savefig(buffer, format="png", dpi=160, bbox_inches="tight")
    plt.close(figura)
    buffer.seek(0)
    return buffer


def grafico_categorias(tabela: pd.DataFrame) -> io.BytesIO:
    """Gráfico de rosca com as 7 maiores categorias e o resto em "Demais"."""
    principais = tabela.head(7)
    valores = list(principais["total"])
    nomes = list(principais["categoria"])
    if len(tabela) > 7:
        valores.append(float(tabela["total"].iloc[7:].sum()))
        nomes.append("Demais")
    figura, eixo = plt.subplots(figsize=(6, 3.4))
    eixo.pie(
        valores,
        colors=CORES_GRAFICO[: len(valores)],
        startangle=90,
        wedgeprops={"width": 0.38, "edgecolor": "white"},
    )
    eixo.legend(
        [f"{n} ({format_brl(v)})" for n, v in zip(nomes, valores, strict=True)],
        loc="center left",
        bbox_to_anchor=(1, 0.5),
        frameon=False,
        fontsize=9,
    )
    return _grafico_png(figura)


def grafico_meses(tabela: pd.DataFrame) -> io.BytesIO:
    """Barras de receitas x despesas dos últimos meses."""
    figura, eixo = plt.subplots(figsize=(7, 3))
    posicoes = range(len(tabela))
    largura = 0.38
    eixo.bar(
        [p - largura / 2 for p in posicoes],
        tabela["receitas"],
        largura,
        label="Receitas",
        color="#10b981",
    )
    eixo.bar(
        [p + largura / 2 for p in posicoes],
        tabela["despesas"],
        largura,
        label="Despesas",
        color="#ef4444",
    )
    eixo.set_xticks(list(posicoes))
    eixo.set_xticklabels([format_month(m)[:3] + "/" + m[2:4] for m in tabela["mes"]])
    eixo.yaxis.set_major_formatter(lambda v, _pos: format_brl(v).replace(",00", ""))
    eixo.spines[["top", "right"]].set_visible(False)
    eixo.legend(frameon=False, fontsize=9)
    eixo.tick_params(labelsize=8)
    return _grafico_png(figura)


class _PdfPlutus(FPDF):
    def header(self) -> None:
        self.set_fill_color(*ROXO)
        self.rect(0, 0, self.w, 14, "F")
        self.set_xy(12, 4)
        self.set_text_color(255, 255, 255)
        self.set_font("DejaVu", "B", 12)
        self.cell(0, 6, "Plutus · Relatório mensal de finanças")
        self.set_text_color(0, 0, 0)
        self.set_y(20)

    def footer(self) -> None:
        self.set_y(-12)
        self.set_font("DejaVu", "", 8)
        self.set_text_color(*CINZA)
        self.cell(
            0,
            6,
            f"Gerado pelo Plutus em {format_date(date.today())} · página {self.page_no()}/{{nb}}",
            align="C",
        )


def _garantir_espaco(pdf: FPDF, altura: float) -> None:
    """Começa uma página nova se o bloco não couber no espaço que sobrou."""
    if pdf.get_y() + altura > pdf.page_break_trigger:
        pdf.add_page()


def _titulo(pdf: FPDF, texto: str, altura_do_bloco: float = 30) -> None:
    _garantir_espaco(pdf, 11 + min(altura_do_bloco, 120))
    pdf.ln(3)
    pdf.set_font("DejaVu", "B", 12)
    pdf.set_text_color(*ROXO)
    pdf.cell(0, 8, texto, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)


def _tabela(
    pdf: FPDF, cabecalho: list[str], linhas: list[list[str]], larguras: list[float]
) -> None:
    pdf.set_font("DejaVu", "B", 9)
    pdf.set_fill_color(245, 243, 255)
    for i, (texto, largura) in enumerate(zip(cabecalho, larguras, strict=True)):
        alinhamento = "R" if i == len(cabecalho) - 1 else "L"
        pdf.cell(largura, 7, texto, border="B", fill=True, align=alinhamento)
    pdf.ln()
    pdf.set_font("DejaVu", "", 9)
    for linha in linhas:
        for i, (texto, largura) in enumerate(zip(linha, larguras, strict=True)):
            alinhamento = "R" if i == len(linha) - 1 else "L"
            pdf.cell(largura, 6.5, texto[:60], border="B", align=alinhamento)
        pdf.ln()


def gerar_relatorio_mensal(
    df: pd.DataFrame, mes: str, orcamentos: list[Orcamento] | None = None
) -> bytes:
    """Gera o PDF do mês (formato '2026-11') e devolve os bytes do arquivo."""
    periodo = pd.Period(mes, "M")
    do_mes = analytics.filtrar(df, periodo.start_time.date(), periodo.end_time.date())
    if do_mes.empty:
        raise ValueError(f"Não há lançamentos em {format_month(mes)}.")

    pdf = _PdfPlutus()
    pdf.add_font("DejaVu", "", str(PASTA_FONTES / "DejaVuSans.ttf"))
    pdf.add_font("DejaVu", "B", str(PASTA_FONTES / "DejaVuSans-Bold.ttf"))
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    # ----- Título e resumo -----
    pdf.set_font("DejaVu", "B", 18)
    pdf.cell(0, 10, format_month(mes).capitalize(), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("DejaVu", "", 9)
    pdf.set_text_color(*CINZA)
    pdf.cell(
        0,
        5,
        f"Período: {format_date(periodo.start_time)} a {format_date(periodo.end_time)}"
        f" · {len(do_mes)} lançamentos",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.set_text_color(0, 0, 0)
    pdf.ln(3)

    r = analytics.resumo(do_mes)
    variacao = analytics.comparar_com_mes_anterior(df, mes)
    cartoes = [
        ("Receitas", format_brl(r.receitas)),
        ("Despesas", format_brl(r.despesas)),
        ("Saldo do mês", format_brl(r.saldo)),
        ("Economia", format_percent(r.taxa_economia) if r.taxa_economia is not None else "—"),
    ]
    largura = (pdf.w - pdf.l_margin - pdf.r_margin - 9) / 4
    y = pdf.get_y()
    for i, (rotulo, valor) in enumerate(cartoes):
        x = pdf.l_margin + i * (largura + 3)
        pdf.set_fill_color(245, 243, 255)
        pdf.rect(x, y, largura, 18, "F")
        pdf.set_xy(x + 3, y + 2.5)
        pdf.set_font("DejaVu", "", 8)
        pdf.set_text_color(*CINZA)
        pdf.cell(largura - 6, 4, rotulo)
        pdf.set_xy(x + 3, y + 8)
        pdf.set_font("DejaVu", "B", 11)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(largura - 6, 6, valor)
    pdf.set_y(y + 21)
    if variacao is not None:
        palavra = "a mais" if variacao > 0 else "a menos"
        pdf.set_font("DejaVu", "", 9)
        frase = f"Você gastou {format_percent(abs(variacao))} {palavra} que no mês anterior."
        pdf.cell(0, 5, frase, new_x="LMARGIN", new_y="NEXT")

    # ----- Gráficos -----
    categorias = analytics.gastos_por_categoria(do_mes)
    if not categorias.empty:
        _titulo(pdf, "Para onde foi o dinheiro", 85)
        pdf.image(grafico_categorias(categorias), w=150)

    ate_o_mes = analytics.filtrar(df, fim=periodo.end_time.date())
    meses = analytics.receitas_despesas_por_mes(ate_o_mes).tail(6)
    _titulo(pdf, "Receitas x despesas nos últimos meses", 75)
    pdf.image(grafico_meses(meses), w=165)

    # ----- Orçamentos -----
    if orcamentos:
        situacoes = budgets.situacao_do_mes(df, orcamentos, mes)
        _titulo(pdf, "Orçamentos do mês", 7 + 6.5 * len(situacoes))
        rotulos = {
            budgets.Nivel.OK: "OK",
            budgets.Nivel.ATENCAO: "Atenção (80%+)",
            budgets.Nivel.ESTOURADO: "Estourado (100%+)",
        }
        _tabela(
            pdf,
            ["Categoria", "Limite", "Gasto", "Situação", "Uso"],
            [
                [
                    s.categoria,
                    format_brl(s.limite),
                    format_brl(s.gasto),
                    rotulos[s.nivel],
                    format_percent(s.percentual),
                ]
                for s in situacoes
            ],
            [52, 32, 32, 42, 28],
        )

    # ----- Tabelas -----
    _titulo(pdf, "Gastos por categoria", 7 + 6.5 * len(categorias))
    _tabela(
        pdf,
        ["Categoria", "Participação", "Total"],
        [
            [c, format_percent(p), format_brl(t)]
            for c, t, p in categorias[["categoria", "total", "percentual"]].itertuples(index=False)
        ],
        [96, 45, 45],
    )

    top = analytics.maiores_despesas(do_mes, 10)
    _titulo(pdf, "Maiores despesas", 7 + 6.5 * len(top))
    _tabela(
        pdf,
        ["Data", "Descrição", "Categoria", "Valor"],
        [
            [format_date(d), desc, cat, format_brl(v)]
            for d, desc, cat, _conta, v in top.itertuples(index=False)
        ],
        [24, 86, 40, 36],
    )

    return bytes(pdf.output())
