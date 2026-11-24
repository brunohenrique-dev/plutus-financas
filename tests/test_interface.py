"""Testes de fumaça da interface com o AppTest do próprio Streamlit.

O AppTest roda o app sem navegador e permite clicar em botões e ler o
que apareceu na tela.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from plutus.ui import estado


@pytest.fixture(autouse=True)
def banco_temporario(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PLUTUS_DB", str(tmp_path / "app.db"))
    estado.obter_banco.clear()


def _rodar_pagina(funcao: Callable[[], None]) -> AppTest:
    def script(nome_modulo: str, nome_funcao: str) -> None:
        import importlib

        getattr(importlib.import_module(nome_modulo), nome_funcao)()

    at = AppTest.from_function(
        script, args=(funcao.__module__, funcao.__name__), default_timeout=60
    )
    return at.run()


def test_app_completo_com_demo() -> None:
    at = AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=60).run()
    assert not at.exception
    assert at.title[0].value.startswith("Bem-vindo")
    next(b for b in at.button if "demonstração" in b.label).click().run()
    assert not at.exception
    assert at.title[0].value == "Painel"
    assert [m.label for m in at.metric] == ["Receitas", "Despesas", "Saldo", "Taxa de economia"]
    assert any("estourado" in e.value for e in at.error)
    assert len(at.error) == 1  # todos os alertas ficam em uma caixa só


@pytest.mark.parametrize(
    "modulo", ["lancamentos", "importar", "orcamentos", "categorias", "relatorios"]
)
def test_paginas_abrem_com_e_sem_dados(modulo: str) -> None:
    import importlib

    from plutus.core.servicos import carregar_demo

    pagina = importlib.import_module(f"plutus.ui.paginas.{modulo}").pagina
    assert not _rodar_pagina(pagina).exception  # banco vazio
    carregar_demo(estado.banco())
    at = _rodar_pagina(pagina)
    assert not at.exception
    assert at.title


def test_importar_exemplo_pela_tela() -> None:
    from plutus.ui.paginas import importar

    at = _rodar_pagina(importar.pagina)
    at.radio[0].set_value("Usar um arquivo de exemplo").run()
    assert any("Formato reconhecido" in s.value for s in at.success)
    next(b for b in at.button if b.label == "Importar lançamentos").click().run()
    assert any("lançamentos importados" in s.value for s in at.success)
    assert estado.banco().contar_transacoes() > 0


def test_criar_orcamento_pela_tela() -> None:
    from plutus.ui.paginas import orcamentos

    at = _rodar_pagina(orcamentos.pagina)
    at.number_input[0].set_value(321.0)
    next(b for b in at.button if b.label == "Salvar orçamento").click().run()
    assert estado.banco().listar_orcamentos()[0].limite == 321.0


def test_treinar_ia_pela_tela() -> None:
    from plutus.core.servicos import carregar_demo
    from plutus.ui.paginas import categorias

    carregar_demo(estado.banco())
    at = _rodar_pagina(categorias.pagina)
    next(b for b in at.button if b.label == "Treinar modelo").click().run()
    assert any("Modelo treinado" in s.value for s in at.success)


def test_lancamento_manual_pela_tela() -> None:
    from plutus.ui.paginas import lancamentos

    at = _rodar_pagina(lancamentos.pagina)
    at.text_input[0].set_value("Feira de domingo")
    at.number_input[0].set_value(55.0)
    next(b for b in at.button if b.label == "Salvar lançamento").click().run()
    df = estado.banco().listar_transacoes()
    assert list(df["descricao"]) == ["Feira de domingo"]
    assert df["valor"].iloc[0] == -55.0
