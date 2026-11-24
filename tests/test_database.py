from datetime import date

from plutus.core.categorizer import regras_padrao
from plutus.core.database import Banco
from plutus.core.models import Orcamento, Origem, Regra, Transacao
from tests.conftest import transacao


def test_banco_novo_vem_com_regras_padrao(banco: Banco) -> None:
    assert len(banco.listar_regras()) == len(regras_padrao())
    assert banco.contar_transacoes() == 0
    assert banco.periodo() is None
    assert banco.listar_transacoes().empty


def test_reabrir_nao_duplica_regras(banco: Banco) -> None:
    Banco(banco.caminho)
    assert len(banco.listar_regras()) == len(regras_padrao())


def test_adicionar_e_listar(banco: Banco) -> None:
    id_ = banco.adicionar_transacao(transacao("2026-11-03", "Padaria", -12.5))
    assert id_ > 0
    df = banco.listar_transacoes()
    assert list(df["descricao"]) == ["Padaria"]
    assert df["data"].iloc[0].date() == date(2026, 11, 3)
    assert banco.periodo() == (date(2026, 11, 3), date(2026, 11, 3))


def test_importacao_ignora_duplicados(banco: Banco) -> None:
    t = Transacao(data=date(2026, 1, 1), descricao="X", valor=-1, hash_importacao="abc")
    assert banco.adicionar_transacoes([t]) == (1, 0)
    assert banco.adicionar_transacoes([t]) == (0, 1)
    assert banco.contar_transacoes() == 1


def test_atualizar_categoria_e_excluir(banco: Banco) -> None:
    id_ = banco.adicionar_transacao(transacao("2026-11-03", "Pet Shop", -50))
    banco.atualizar_categoria(id_, "Pets", Origem.MANUAL)
    linha = banco.listar_transacoes().iloc[0]
    assert (linha["categoria"], linha["origem_categoria"]) == ("Pets", "manual")
    assert banco.excluir_transacoes([id_]) == 1
    assert banco.contar_transacoes() == 0


def test_substituir_regras_remove_repetidas(banco: Banco) -> None:
    total = banco.substituir_regras(
        [
            Regra(palavra_chave="pet", categoria="Pets"),
            Regra(palavra_chave="PET", categoria="Animais"),
            Regra(palavra_chave="uber", categoria="Transporte"),
        ]
    )
    assert total == 2
    assert {(r.palavra_chave, r.categoria) for r in banco.listar_regras()} == {
        ("PET", "Animais"),
        ("uber", "Transporte"),
    }


def test_orcamentos_upsert_e_remover(banco: Banco) -> None:
    banco.salvar_orcamento(Orcamento(categoria="Lazer", limite=100))
    banco.salvar_orcamento(Orcamento(categoria="Lazer", limite=150))
    assert banco.listar_orcamentos() == [Orcamento(categoria="Lazer", limite=150)]
    banco.remover_orcamento("Lazer")
    assert banco.listar_orcamentos() == []


def test_apagar_tudo_mantem_regras(banco: Banco) -> None:
    banco.adicionar_transacao(transacao("2026-11-03", "Padaria", -12.5))
    banco.salvar_orcamento(Orcamento(categoria="Lazer", limite=100))
    banco.apagar_tudo()
    assert banco.contar_transacoes() == 0
    assert banco.listar_orcamentos() == []
    assert banco.listar_regras()


def test_configuracoes(banco: Banco) -> None:
    assert banco.obter_config("x", "padrão") == "padrão"
    banco.salvar_config("x", "1")
    banco.salvar_config("x", "2")
    assert banco.obter_config("x") == "2"


def test_erro_desfaz_a_operacao(banco: Banco) -> None:
    import sqlite3

    import pytest

    with pytest.raises(sqlite3.IntegrityError), banco._conexao() as con:
        con.execute("INSERT INTO orcamentos (categoria, limite) VALUES ('A', 10)")
        con.execute("INSERT INTO orcamentos (categoria, limite) VALUES ('B', -1)")
    assert banco.listar_orcamentos() == []
