import pytest

from plutus.core.categorizer import REGRAS_PADRAO, CategorizadorPorRegras, regras_padrao
from plutus.core.models import Regra


@pytest.fixture
def categorizador() -> CategorizadorPorRegras:
    return CategorizadorPorRegras(regras_padrao())


@pytest.mark.parametrize(
    ("descricao", "categoria"),
    [
        ("PAG*IFOOD SAO PAULO", "Alimentação"),
        ("Uber *Trip", "Transporte"),
        ("Uber Eats *Sushi", "Alimentação"),  # a regra mais longa vence
        ("SUPERMERCADO BOM PREÇO", "Mercado"),
        ("Farmácia Popular", "Saúde"),
        ("Netflix.com", "Assinaturas"),
        ("Salário - Empresa X", "Salário"),
        ("CONTA DE ÁGUA", "Contas da casa"),
    ],
)
def test_regras_padrao(
    categorizador: CategorizadorPorRegras, descricao: str, categoria: str
) -> None:
    assert categorizador.categorizar(descricao) == categoria


def test_borda_de_palavra(categorizador: CategorizadorPorRegras) -> None:
    # "bar" é Lazer, mas "Barbearia" não deve cair em Lazer.
    assert categorizador.categorizar("Bar do Zé") == "Lazer"
    assert categorizador.categorizar("Barbearia Navalha") is None


def test_sem_regra_vai_para_outros(categorizador: CategorizadorPorRegras) -> None:
    assert categorizador.categorizar("Pet Shop Amigo") is None
    assert categorizador.categorizar_ou_padrao("Pet Shop Amigo") == "Outros"


def test_regras_personalizadas() -> None:
    c = CategorizadorPorRegras([Regra(palavra_chave="Pet Shop", categoria="Pets")])
    assert c.categorizar("RAÇÃO E CIA PET SHOP") == "Pets"


def test_regras_padrao_sem_palavras_repetidas() -> None:
    palavras = [p for lista in REGRAS_PADRAO.values() for p in lista]
    assert len(palavras) == len(set(palavras))
