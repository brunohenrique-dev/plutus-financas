from plutus.core import servicos
from plutus.core.database import Banco
from plutus.core.demo import ARQUIVOS, PASTA_EXEMPLOS
from plutus.core.importer import MAPEAMENTOS_PRONTOS
from plutus.core.ml import ClassificadorIA
from plutus.core.models import Origem, Regra
from tests.conftest import transacao


def test_carregar_demo(banco_demo: Banco) -> None:
    df = banco_demo.listar_transacoes()
    assert len(df) > 150
    assert set(df["conta"]) == {"Conta digital", "Banco tradicional", "Cartão de crédito"}
    assert {"Pets", "Cuidados pessoais"} <= set(
        df.loc[df["origem_categoria"] == "manual", "categoria"]
    )
    assert len(banco_demo.listar_orcamentos()) == len(servicos.ORCAMENTOS_DEMO)


def test_importar_duas_vezes_nao_duplica(banco: Banco) -> None:
    arquivo, conta = ARQUIVOS["fatura_cartao"]
    conteudo = (PASTA_EXEMPLOS / arquivo).read_bytes()
    _, inseridos, duplicados = servicos.importar_csv(
        banco, conteudo, MAPEAMENTOS_PRONTOS["fatura_cartao"], conta
    )
    assert inseridos > 0 and duplicados == 0
    _, inseridos2, duplicados2 = servicos.importar_csv(
        banco, conteudo, MAPEAMENTOS_PRONTOS["fatura_cartao"], conta
    )
    assert (inseridos2, duplicados2) == (0, inseridos)


def test_categorizador_regras_primeiro_depois_ia(banco_demo: Banco) -> None:
    ia = ClassificadorIA()
    servicos.treinar_ia(banco_demo, ia)
    # IA desligada: sem regra, fica em Outros
    categorizar = servicos.criar_categorizador(banco_demo, ia)
    assert categorizar("Pet Shop Bicho Feliz") == ("Outros", Origem.NENHUMA)
    # IA ligada
    banco_demo.salvar_config(servicos.CHAVE_USAR_IA, "1")
    categorizar = servicos.criar_categorizador(banco_demo, ia)
    assert categorizar("Pet Shop Bicho Feliz") == ("Pets", Origem.IA)
    assert categorizar("Uber *Trip") == ("Transporte", Origem.REGRA)
    assert categorizar("zzzz qqqq") == ("Outros", Origem.NENHUMA)


def test_recategorizar_respeita_manual(banco: Banco) -> None:
    id_manual = banco.adicionar_transacao(transacao("2026-11-01", "Pet Shop", -10, "Pets"))
    banco.adicionar_transacao(
        transacao("2026-11-02", "Pet Shop Outro", -10).model_copy(
            update={"origem_categoria": Origem.NENHUMA}
        )
    )
    banco.substituir_regras([Regra(palavra_chave="pet shop", categoria="Animais")])
    assert servicos.recategorizar(banco) == 1
    df = banco.listar_transacoes().set_index("id")
    assert df.loc[id_manual, "categoria"] == "Pets"
    assert set(df["categoria"]) == {"Pets", "Animais"}
    assert servicos.recategorizar(banco) == 0


def test_dados_de_treino_excluem_outros_e_ia(banco_demo: Banco) -> None:
    treino = servicos.dados_de_treino(banco_demo.listar_transacoes())
    assert "Outros" not in set(treino["categoria"])
    assert set(treino["origem_categoria"]) <= {"manual", "regra"}
