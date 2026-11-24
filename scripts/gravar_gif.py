"""Grava um GIF curto navegando pelo Plutus (para o README e o LinkedIn).

Pré-requisitos: os mesmos do capturar_telas.py, mais o ffmpeg instalado.
O app precisa estar rodando com um banco que JÁ tenha os dados de demonstração.

Uso:
    python scripts/gravar_gif.py [http://localhost:8599]
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8599"
SAIDA = Path(__file__).resolve().parents[1] / "docs" / "screenshots" / "plutus-demo.gif"


def esperar(page: Page, ms: int = 1500) -> None:
    page.wait_for_timeout(500)
    page.wait_for_selector('[data-testid="stStatusWidget"]', state="detached", timeout=30000)
    page.wait_for_timeout(ms)


def main() -> None:
    pasta_video = Path(tempfile.mkdtemp())
    with sync_playwright() as p:
        navegador = p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROMIUM"))
        contexto = navegador.new_context(
            locale="pt-BR",
            viewport={"width": 1280, "height": 760},
            record_video_dir=str(pasta_video),
            record_video_size={"width": 1280, "height": 760},
        )
        page = contexto.new_page()
        page.goto(URL)
        page.get_by_role("heading", name="Painel").wait_for(timeout=60000)
        esperar(page, 2500)
        page.mouse.move(700, 500)
        page.mouse.wheel(0, 650)
        esperar(page, 2000)
        nav = page.get_by_test_id("stSidebarNav")
        for nome, pausa in [("Lançamentos", 2200), ("Orçamentos", 2500), ("Relatórios", 1200)]:
            nav.get_by_role("link", name=nome).click()
            esperar(page, pausa)
        page.get_by_role("button", name="Gerar PDF").click()
        page.get_by_role("button", name="Baixar relatório").wait_for(timeout=60000)
        esperar(page, 1800)
        video = page.video
        contexto.close()
        navegador.close()
        assert video is not None
        origem = video.path()

    filtro = (
        "fps=8,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];"
        "[b][p]paletteuse=dither=bayer:bayer_scale=4"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-ss",
            "0.8",
            "-i",
            str(origem),
            "-vf",
            filtro,
            str(SAIDA),
        ],
        check=True,
    )
    print(f"GIF salvo em {SAIDA} ({SAIDA.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
