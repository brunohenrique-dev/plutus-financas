"""Persistência com SQLite (o banco de dados que já vem com o Python).

O SQLite guarda tudo em um único arquivo (por padrão ``data/plutus.db``).
Usamos o módulo ``sqlite3`` da biblioteca padrão com SQL simples e
parâmetros "?" (que evitam SQL injection).
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import date
from pathlib import Path

import pandas as pd

from plutus.core.categorizer import regras_padrao
from plutus.core.models import Orcamento, Origem, Regra, Transacao

CAMINHO_PADRAO = Path("data") / "plutus.db"

COLUNAS_TRANSACOES = [
    "id",
    "data",
    "descricao",
    "valor",
    "categoria",
    "conta",
    "origem_categoria",
]

ESQUEMA = """
CREATE TABLE IF NOT EXISTS transacoes (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    data             TEXT    NOT NULL,          -- formato ISO: 2026-11-24
    descricao        TEXT    NOT NULL,
    valor            REAL    NOT NULL,          -- positivo = receita, negativo = despesa
    categoria        TEXT    NOT NULL,
    conta            TEXT    NOT NULL,
    origem_categoria TEXT    NOT NULL,
    hash_importacao  TEXT    UNIQUE             -- evita importar o mesmo lançamento 2 vezes
);
CREATE INDEX IF NOT EXISTS idx_transacoes_data ON transacoes (data);

CREATE TABLE IF NOT EXISTS regras (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    palavra_chave TEXT NOT NULL UNIQUE,
    categoria    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orcamentos (
    categoria TEXT PRIMARY KEY,
    limite    REAL NOT NULL CHECK (limite > 0)
);

CREATE TABLE IF NOT EXISTS configuracoes (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);
"""


class Banco:
    """Acesso ao banco de dados do Plutus."""

    def __init__(self, caminho: str | Path = CAMINHO_PADRAO) -> None:
        self.caminho = Path(caminho)
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        with self._conexao() as con:
            con.executescript(ESQUEMA)
            # Na primeira execução, a tabela de regras vem com as regras padrão.
            if con.execute("SELECT COUNT(*) FROM regras").fetchone()[0] == 0:
                con.executemany(
                    "INSERT INTO regras (palavra_chave, categoria) VALUES (?, ?)",
                    [(r.palavra_chave, r.categoria) for r in regras_padrao()],
                )

    @contextmanager
    def _conexao(self) -> Iterator[sqlite3.Connection]:
        """Abre uma conexão, confirma (commit) no fim e sempre fecha."""
        con = sqlite3.connect(self.caminho)
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

    # ------------------------------------------------------------------
    # Transações
    # ------------------------------------------------------------------
    def adicionar_transacao(self, t: Transacao) -> int:
        """Grava um lançamento e devolve o id criado."""
        with self._conexao() as con:
            cursor = con.execute(
                "INSERT INTO transacoes (data, descricao, valor, categoria, conta, "
                "origem_categoria, hash_importacao) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    t.data.isoformat(),
                    t.descricao,
                    t.valor,
                    t.categoria,
                    t.conta,
                    t.origem_categoria.value,
                    t.hash_importacao,
                ),
            )
            return int(cursor.lastrowid or 0)

    def adicionar_transacoes(self, transacoes: Iterable[Transacao]) -> tuple[int, int]:
        """Grava vários lançamentos e ignora os já importados.

        Devolve ``(inseridos, duplicados)``.
        """
        inseridos = duplicados = 0
        with self._conexao() as con:
            for t in transacoes:
                cursor = con.execute(
                    "INSERT OR IGNORE INTO transacoes (data, descricao, valor, categoria, "
                    "conta, origem_categoria, hash_importacao) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        t.data.isoformat(),
                        t.descricao,
                        t.valor,
                        t.categoria,
                        t.conta,
                        t.origem_categoria.value,
                        t.hash_importacao,
                    ),
                )
                if cursor.rowcount == 1:
                    inseridos += 1
                else:
                    duplicados += 1
        return inseridos, duplicados

    def listar_transacoes(self) -> pd.DataFrame:
        """Devolve todos os lançamentos como uma tabela do pandas."""
        with self._conexao() as con:
            df = pd.read_sql_query(
                f"SELECT {', '.join(COLUNAS_TRANSACOES)} FROM transacoes ORDER BY data, id",
                con,
            )
        df["data"] = pd.to_datetime(df["data"])
        df["valor"] = df["valor"].astype(float)
        return df

    def contar_transacoes(self) -> int:
        with self._conexao() as con:
            return int(con.execute("SELECT COUNT(*) FROM transacoes").fetchone()[0])

    def atualizar_categoria(self, id_: int, categoria: str, origem: Origem = Origem.MANUAL) -> None:
        with self._conexao() as con:
            con.execute(
                "UPDATE transacoes SET categoria = ?, origem_categoria = ? WHERE id = ?",
                (categoria, origem.value, id_),
            )

    def excluir_transacoes(self, ids: Iterable[int]) -> int:
        lista = [(int(i),) for i in ids]
        with self._conexao() as con:
            con.executemany("DELETE FROM transacoes WHERE id = ?", lista)
        return len(lista)

    def apagar_tudo(self) -> None:
        """Remove lançamentos e orçamentos (as regras e configurações ficam)."""
        with self._conexao() as con:
            con.execute("DELETE FROM transacoes")
            con.execute("DELETE FROM orcamentos")

    def periodo(self) -> tuple[date, date] | None:
        """Primeira e última data com lançamentos (ou ``None`` se vazio)."""
        with self._conexao() as con:
            inicio, fim = con.execute("SELECT MIN(data), MAX(data) FROM transacoes").fetchone()
        if inicio is None:
            return None
        return date.fromisoformat(inicio), date.fromisoformat(fim)

    # ------------------------------------------------------------------
    # Regras de categorização
    # ------------------------------------------------------------------
    def listar_regras(self) -> list[Regra]:
        with self._conexao() as con:
            linhas = con.execute(
                "SELECT id, palavra_chave, categoria FROM regras ORDER BY categoria, palavra_chave"
            ).fetchall()
        return [Regra(id=i, palavra_chave=p, categoria=c) for i, p, c in linhas]

    def substituir_regras(self, regras: Iterable[Regra]) -> int:
        """Troca todas as regras pelas informadas (usado pelo editor da tela)."""
        unicas: dict[str, Regra] = {}
        for r in regras:
            unicas[r.palavra_chave.lower()] = r  # a última com a mesma palavra vence
        with self._conexao() as con:
            con.execute("DELETE FROM regras")
            con.executemany(
                "INSERT INTO regras (palavra_chave, categoria) VALUES (?, ?)",
                [(r.palavra_chave, r.categoria) for r in unicas.values()],
            )
        return len(unicas)

    # ------------------------------------------------------------------
    # Orçamentos
    # ------------------------------------------------------------------
    def listar_orcamentos(self) -> list[Orcamento]:
        with self._conexao() as con:
            linhas = con.execute(
                "SELECT categoria, limite FROM orcamentos ORDER BY categoria"
            ).fetchall()
        return [Orcamento(categoria=c, limite=v) for c, v in linhas]

    def salvar_orcamento(self, orcamento: Orcamento) -> None:
        """Cria ou atualiza (upsert) o limite de uma categoria."""
        with self._conexao() as con:
            con.execute(
                "INSERT INTO orcamentos (categoria, limite) VALUES (?, ?) "
                "ON CONFLICT(categoria) DO UPDATE SET limite = excluded.limite",
                (orcamento.categoria, orcamento.limite),
            )

    def remover_orcamento(self, categoria: str) -> None:
        with self._conexao() as con:
            con.execute("DELETE FROM orcamentos WHERE categoria = ?", (categoria,))

    # ------------------------------------------------------------------
    # Configurações simples (chave/valor)
    # ------------------------------------------------------------------
    def obter_config(self, chave: str, padrao: str = "") -> str:
        with self._conexao() as con:
            linha = con.execute(
                "SELECT valor FROM configuracoes WHERE chave = ?", (chave,)
            ).fetchone()
        return str(linha[0]) if linha else padrao

    def salvar_config(self, chave: str, valor: str) -> None:
        with self._conexao() as con:
            con.execute(
                "INSERT INTO configuracoes (chave, valor) VALUES (?, ?) "
                "ON CONFLICT(chave) DO UPDATE SET valor = excluded.valor",
                (chave, valor),
            )
