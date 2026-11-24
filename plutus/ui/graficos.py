"""Gráficos interativos do painel com Plotly."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from plutus.core.formatting import format_month

CORES = [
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
VERDE, VERMELHO, ROXO = "#10b981", "#ef4444", "#7c3aed"


def _estilo(figura: go.Figure, altura: int = 360) -> go.Figure:
    """Aparência comum: moeda brasileira (vírgula nos centavos) e margens enxutas."""
    figura.update_layout(
        separators=",.",  # decimal "," e milhar "."
        height=altura,
        margin={"l": 10, "r": 10, "t": 10, "b": 10},
        legend={"orientation": "h", "y": -0.15},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "sans-serif"},
    )
    return figura


def _rotulo_mes(meses: pd.Series) -> list[str]:
    return [format_month(m)[:3].capitalize() + "/" + m[2:4] for m in meses]


def rosca_categorias(tabela: pd.DataFrame) -> go.Figure:
    figura = px.pie(
        tabela, names="categoria", values="total", hole=0.55, color_discrete_sequence=CORES
    )
    figura.update_traces(
        textposition="inside",
        textinfo="percent",
        hovertemplate="<b>%{label}</b><br>R$ %{value:,.2f}<br>%{percent}<extra></extra>",
    )
    return _estilo(figura)


def barras_mensais(tabela: pd.DataFrame) -> go.Figure:
    rotulos = _rotulo_mes(tabela["mes"])
    figura = go.Figure()
    figura.add_bar(
        x=rotulos,
        y=tabela["receitas"],
        name="Receitas",
        marker_color=VERDE,
        hovertemplate="Receitas: R$ %{y:,.2f}<extra></extra>",
    )
    figura.add_bar(
        x=rotulos,
        y=tabela["despesas"],
        name="Despesas",
        marker_color=VERMELHO,
        hovertemplate="Despesas: R$ %{y:,.2f}<extra></extra>",
    )
    figura.add_scatter(
        x=rotulos,
        y=tabela["saldo"],
        name="Saldo do mês",
        mode="lines+markers",
        line={"color": ROXO, "width": 3},
        hovertemplate="Saldo: R$ %{y:,.2f}<extra></extra>",
    )
    figura.update_layout(barmode="group", yaxis={"tickprefix": "R$ ", "tickformat": ",.0f"})
    return _estilo(figura)


def evolucao_categorias(tabela: pd.DataFrame, categorias: list[str]) -> go.Figure:
    dados = tabela[tabela["categoria"].isin(categorias)].copy()
    dados["rotulo"] = _rotulo_mes(dados["mes"])
    figura = px.line(
        dados,
        x="rotulo",
        y="total",
        color="categoria",
        markers=True,
        color_discrete_sequence=CORES,
        labels={"rotulo": "", "total": "", "categoria": "Categoria"},
    )
    figura.update_traces(hovertemplate="%{fullData.name}: R$ %{y:,.2f}<extra></extra>")
    figura.update_layout(yaxis={"tickprefix": "R$ ", "tickformat": ",.0f"})
    return _estilo(figura)


def linha_saldo(tabela: pd.DataFrame) -> go.Figure:
    figura = go.Figure()
    figura.add_scatter(
        x=tabela["data"],
        y=tabela["saldo"],
        mode="lines",
        fill="tozeroy",
        line={"color": ROXO, "width": 2},
        fillcolor="rgba(124,58,237,0.12)",
        hovertemplate="%{x|%d/%m/%Y}<br>Saldo: R$ %{y:,.2f}<extra></extra>",
    )
    figura.update_layout(
        xaxis={"tickformat": "%d/%m"},
        yaxis={"tickprefix": "R$ ", "tickformat": ",.0f"},
        showlegend=False,
    )
    return _estilo(figura, 300)
