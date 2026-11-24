"""Gera os extratos de demonstração (dados 100% inventados).

Os três CSVs em ``data/exemplos`` foram criados por este módulo, cada um
em um formato comum de banco brasileiro. Usamos um gerador aleatório com
semente fixa (42) para que os arquivos saiam sempre iguais.
"""

from __future__ import annotations

import hashlib
import random
from datetime import date
from pathlib import Path

# Os CSVs ficam em data/exemplos na raiz do projeto. Se o pacote foi instalado
# em outro lugar (ex.: dentro do Docker), procuramos na pasta atual.
_PASTA_NO_PROJETO = Path(__file__).resolve().parents[2] / "data" / "exemplos"
PASTA_EXEMPLOS = (
    _PASTA_NO_PROJETO if _PASTA_NO_PROJETO.exists() else Path.cwd() / "data" / "exemplos"
)
MESES_DEMO = ["2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]
ULTIMO_DIA_DEMO = date(2026, 11, 20)

ARQUIVOS = {
    "conta_digital": ("conta_digital.csv", "Conta digital"),
    "banco_tradicional": ("banco_tradicional.csv", "Banco tradicional"),
    "fatura_cartao": ("fatura_cartao.csv", "Cartão de crédito"),
}

# Lançamentos manuais que o demo cria e categoriza "à mão", para a IA aprender
# categorias que não existem nas regras (ex.: Pets, Cuidados pessoais).
CATEGORIAS_MANUAIS_DEMO = {
    "pet shop": "Pets",
    "clinica veterinaria": "Pets",
    "racao": "Pets",
    "barbearia": "Cuidados pessoais",
    "salao de beleza": "Cuidados pessoais",
    "manicure": "Cuidados pessoais",
}


def _dia(mes: str, dia: int) -> date:
    ano, numero = (int(p) for p in mes.split("-"))
    return date(ano, numero, min(dia, 28))


def _valor(rng: random.Random, minimo: float, maximo: float) -> float:
    return round(rng.uniform(minimo, maximo), 2)


def gerar_lancamentos(rng: random.Random) -> dict[str, list[tuple[date, str, float]]]:
    """Cria a lista (data, descrição, valor) de cada conta."""
    conta: list[tuple[date, str, float]] = []
    banco: list[tuple[date, str, float]] = []
    cartao: list[tuple[date, str, float]] = []

    for indice, mes in enumerate(MESES_DEMO):
        # ---- Conta digital: salário, pix e gastos do dia a dia ----
        conta.append((_dia(mes, 5), "Salário - Horizonte Serviços Ltda", 7200.00))
        conta.append((_dia(mes, 6), "Aplicação CDB Liquidez Diária", -_valor(rng, 300, 700)))
        conta.append(
            (_dia(mes, 10), "Transferência Pix enviado - Maria Souza", -_valor(rng, 80, 250))
        )
        for _ in range(rng.randint(5, 8)):
            local = rng.choice(
                [
                    "iFood *Sabor Caseiro",
                    "iFood *Burguer da Vila",
                    "Uber Eats *Sushi Ken",
                    "Padaria Pão Dourado",
                    "Restaurante Tempero Mineiro",
                ]
            )
            conta.append((_dia(mes, rng.randint(1, 20)), local, -_valor(rng, 25, 95)))
        for _ in range(rng.randint(4, 7)):
            corrida = rng.choice(["Uber *Trip", "99app *Corrida"])
            conta.append((_dia(mes, rng.randint(1, 20)), corrida, -_valor(rng, 12, 48)))
        if indice % 2 == 1:
            conta.append(
                (_dia(mes, 18), "Recebimento freela design de logo", _valor(rng, 400, 900))
            )
        conta.append((_dia(mes, 15), "Academia Corpo em Forma", -119.90))
        conta.append(
            (
                _dia(mes, 21),
                rng.choice(["Barbearia Navalha de Ouro", "Salão de Beleza Estilo"]),
                -_valor(rng, 45, 90),
            )
        )

        # ---- Banco tradicional: contas fixas da casa ----
        banco.append((_dia(mes, 1), "SALDO ANTERIOR", 0.0))
        banco.append((_dia(mes, 5), "ALUGUEL APTO 302", -1650.00))
        banco.append((_dia(mes, 5), "CONDOMINIO RES. JARDINS", -480.00))
        banco.append((_dia(mes, 9), "CONTA DE ENERGIA - DISTRIBUIDORA", -_valor(rng, 140, 260)))
        banco.append((_dia(mes, 11), "AGUA E SANEAMENTO", -_valor(rng, 70, 120)))
        banco.append((_dia(mes, 12), "INTERNET FIBRA 500MB", -109.90))
        banco.append((_dia(mes, 14), "TELEFONIA CELULAR PLANO", -59.90))
        banco.append((_dia(mes, 20), "MENSALIDADE CURSO DE PYTHON", -189.00))
        if indice in (1, 4):
            banco.append((_dia(mes, 25), "IPTU PARCELA", -210.00))
        banco.append((_dia(mes, 28), "SALDO DO DIA", 0.0))

        # ---- Cartão de crédito: mercado, assinaturas e compras ----
        for _ in range(rng.randint(3, 5)):
            cartao.append(
                (
                    _dia(mes, rng.randint(1, 20)),
                    rng.choice(
                        [
                            "Supermercado Bom Preço",
                            "Hortifruti Verde Vida",
                            "Atacadão Econômico",
                            "Açougue Boi Nobre",
                        ]
                    ),
                    -_valor(rng, 60, 380),
                )
            )
        cartao.append((_dia(mes, 3), "Netflix.com", -44.90))
        cartao.append((_dia(mes, 4), "Spotify", -21.90))
        cartao.append((_dia(mes, 8), "Posto Estrela Combustível", -_valor(rng, 150, 260)))
        cartao.append(
            (_dia(mes, rng.randint(1, 20)), "Drogaria Saúde Total", -_valor(rng, 30, 160))
        )
        if rng.random() < 0.7:
            cartao.append((_dia(mes, rng.randint(1, 20)), "Cinema Cine Arte", -_valor(rng, 40, 90)))
        if rng.random() < 0.6:
            cartao.append(
                (
                    _dia(mes, rng.randint(1, 20)),
                    "Marketplace *Fone Bluetooth",
                    -_valor(rng, 90, 350),
                )
            )
        cartao.append(
            (
                _dia(mes, rng.randint(1, 20)),
                rng.choice(["Pet Shop Amigo Fiel", "Ração e Cia Pet Shop"]),
                -_valor(rng, 60, 180),
            )
        )
        cartao.append((_dia(mes, 2), "Pagamento recebido", 1500.00))

    # Um gasto alto em novembro para disparar o alerta de orçamento.
    cartao.append((date(2026, 11, 16), "Loja Eletrônicos Center - Notebook", -2899.00))

    def ate_hoje(lista: list[tuple[date, str, float]]) -> list[tuple[date, str, float]]:
        return sorted((x for x in lista if x[0] <= ULTIMO_DIA_DEMO), key=lambda x: x[0])

    return {
        "conta_digital": ate_hoje(conta),
        "banco_tradicional": ate_hoje(banco),
        "fatura_cartao": ate_hoje(cartao),
    }


def escrever_exemplos(pasta: Path = PASTA_EXEMPLOS) -> list[Path]:
    """Grava os três CSVs de exemplo, cada um no formato do seu "banco"."""
    pasta.mkdir(parents=True, exist_ok=True)
    dados = gerar_lancamentos(random.Random(42))
    caminhos = []

    linhas = ["Data,Valor,Identificador,Descrição"]
    for i, (d, desc, valor) in enumerate(dados["conta_digital"]):
        ident = hashlib.md5(f"{d}{desc}{i}".encode()).hexdigest()[:12]
        linhas.append(f"{d:%d/%m/%Y},{valor:.2f},{ident},{desc}")
    caminho = pasta / ARQUIVOS["conta_digital"][0]
    caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    caminhos.append(caminho)

    linhas = ["data;lançamento;ag./origem;valor (R$);saldos (R$)"]
    saldo = 3200.00
    for d, desc, valor in dados["banco_tradicional"]:
        saldo += valor
        valor_txt = (
            ""
            if valor == 0
            else f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        )
        saldo_txt = f"{saldo:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        linhas.append(f"{d:%d/%m/%Y};{desc};0123;{valor_txt};{saldo_txt}")
    caminho = pasta / ARQUIVOS["banco_tradicional"][0]
    # Bancos tradicionais costumam exportar em latin-1 (ISO-8859-1).
    caminho.write_text("\n".join(linhas) + "\n", encoding="latin-1")
    caminhos.append(caminho)

    linhas = ["date,title,amount"]
    for d, desc, valor in dados["fatura_cartao"]:
        # Na fatura, compras aparecem como valores positivos.
        linhas.append(f"{d:%Y-%m-%d},{desc},{-valor:.2f}")
    caminho = pasta / ARQUIVOS["fatura_cartao"][0]
    caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    caminhos.append(caminho)
    return caminhos
