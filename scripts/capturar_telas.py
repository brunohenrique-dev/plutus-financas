"""Tira os prints do README com o Playwright (navegador automatizado).

Pré-requisitos:
    pip install playwright && playwright install chromium
    PLUTUS_DB=/tmp/plutus-prints.db streamlit run app.py --server.port 8599

Uso:
    python scripts/capturar_telas.py [http://localhost:8599]
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8599"
PASTA = Path(__file__).resolve().parents[1] / "docs" / "screenshots"


def esperar(page: Page) -> None:
    """Espera o Streamlit terminar de rodar o script e os gráficos aparecerem."""
    page.wait_for_timeout(600)
    page.wait_for_selector('[data-testid="stStatusWidget"]', state="detached", timeout=30000)
    page.wait_for_timeout(1200)


def ir_para(page: Page, nome: str) -> None:
    page.get_by_test_id("stSidebarNav").get_by_role("link", name=nome).click()
    esperar(page)


def print_(page: Page, arquivo: str, altura: int = 900) -> None:
    page.set_viewport_size({"width": 1440, "height": altura})
    esperar(page)
    page.screenshot(path=str(PASTA / arquivo))
    print("ok", arquivo)


def main() -> None:
    PASTA.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        # PLAYWRIGHT_CHROMIUM permite apontar para um Chromium já instalado (opcional).
        navegador = p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM"))
        contexto = navegador.new_context(
            locale="pt-BR",
            viewport={"width": 1440, "height": 900},
            device_scale_factor=1.25,
            accept_downloads=True,
        )
        page = contexto.new_page()
        page.goto(URL)
        page.get_by_role("heading", name="Bem-vindo ao Plutus").wait_for(timeout=60000)
        print_(page, "00-boas-vindas.png", 760)

        page.get_by_role("button", name="Carregar dados de demonstração").click()
        page.get_by_role("heading", name="Painel").wait_for(timeout=60000)
        print_(page, "01-painel.png", 2000)

        ir_para(page, "Lançamentos")
        print_(page, "02-lancamentos.png", 1050)

        ir_para(page, "Importar extrato")
        page.get_by_text("Usar um arquivo de exemplo").click()
        esperar(page)
        print_(page, "03-importar.png", 1250)

        ir_para(page, "Orçamentos")
        print_(page, "04-orcamentos.png", 1250)

        ir_para(page, "Categorias e regras")
        print_(page, "05-regras.png", 900)
        page.get_by_role("tab", name="🧠 IA").click()
        page.get_by_role("button", name="Treinar modelo").click()
        page.get_by_text("Modelo treinado").wait_for(timeout=60000)
        print_(page, "06-ia.png", 900)

        ir_para(page, "Relatórios")
        page.get_by_role("button", name="Gerar PDF").click()
        page.get_by_role("button", name="Baixar relatório").wait_for(timeout=60000)
        print_(page, "07-relatorios.png", 900)
        with page.expect_download() as download:
            page.get_by_role("button", name="Baixar relatório").click()
        download.value.save_as(str(PASTA.parent / "exemplo-relatorio.pdf"))
        print("ok exemplo-relatorio.pdf")
        navegador.close()


if __name__ == "__main__":
    main()
