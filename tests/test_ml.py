import pytest

from plutus.core.ml import ClassificadorIA

DESCRICOES = [
    "Pet Shop Amigo",
    "Ração Pet Shop",
    "Clínica Veterinária",
    "Pet Center",
    "Barbearia do Zé",
    "Salão de Beleza",
    "Barbearia Navalha",
    "Manicure Ana",
    "Uber Trip",
    "99app Corrida",
    "Uber *Trip SP",
    "Posto Combustível",
] * 2
CATEGORIAS = (["Pets"] * 4 + ["Cuidados pessoais"] * 4 + ["Transporte"] * 4) * 2


def test_treina_e_sugere() -> None:
    ia = ClassificadorIA()
    assert not ia.treinado
    assert ia.sugerir("qualquer") is None
    resultado = ia.treinar(DESCRICOES, CATEGORIAS)
    assert ia.treinado
    assert resultado.exemplos == 24 and resultado.categorias == 3
    assert resultado.acuracia is not None and resultado.acuracia > 0.6
    sugestao = ia.sugerir("PET SHOP BICHO FELIZ")
    assert sugestao is not None and sugestao.categoria == "Pets"
    assert 0 < sugestao.confianca <= 1


def test_confianca_minima_alta_devolve_none() -> None:
    ia = ClassificadorIA(confianca_minima=1.01)
    ia.treinar(DESCRICOES, CATEGORIAS)
    assert ia.sugerir("Pet Shop") is None


def test_poucos_dados() -> None:
    with pytest.raises(ValueError, match="pelo menos"):
        ClassificadorIA().treinar(["a"] * 5, ["x"] * 5)
    with pytest.raises(ValueError, match="pelo menos"):
        ClassificadorIA().treinar(["a"] * 20, ["x"] * 20)


def test_tamanhos_diferentes() -> None:
    with pytest.raises(ValueError, match="mesmo tamanho"):
        ClassificadorIA().treinar(["a", "b"], ["x"])


def test_sem_validacao_cruzada_com_classe_unica() -> None:
    descricoes = [f"Uber {i}" for i in range(10)] + ["Pet Shop"]
    resultado = ClassificadorIA().treinar(descricoes, ["Transporte"] * 10 + ["Pets"])
    assert resultado.acuracia is None
