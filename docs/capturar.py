"""Reproduz a demonstração local e salva as imagens do README.

Execute com a aplicação ativa e uma base de demonstração nova.
Dependência opcional: pip install playwright; python -m playwright install chromium.
"""

import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

PASTA = Path(__file__).parent


with sync_playwright() as playwright:
    navegador = playwright.chromium.launch()
    pagina = navegador.new_page(viewport={"width": 1080, "height": 900}, locale="pt-BR")
    pagina.set_viewport_size({"width": 360, "height": 800})
    pagina.goto(os.getenv("DEMO_URL", "http://127.0.0.1:8710"))
    pagina.get_by_role("button", name="Operador 1").click()
    expect(pagina.get_by_role("article")).to_have_count(3)
    pagina.screenshot(path=PASTA / "operador.png", full_page=True)

    def contar(sku, quantidade):
        tarefa = pagina.get_by_role("article").filter(has_text=sku)
        tarefa.get_by_label("Unidades").fill(str(quantidade))
        tarefa.get_by_role("button", name="Registrar").click()
        expect(tarefa).to_have_count(0)

    for sku, quantidade in [("CX-01", 18), ("FT-02", 12), ("LT-03", 7)]:
        contar(sku, quantidade)
    pagina.get_by_role("button", name="Operador 2").click()
    for sku, quantidade in [("CX-01", 18), ("LT-03", 6)]:
        contar(sku, quantidade)
    pagina.set_viewport_size({"width": 1080, "height": 900})
    pagina.get_by_role("button", name="Supervisão").click()
    pagina.get_by_label("Unidades").fill("6")
    pagina.get_by_label("Justificativa").fill(
        "Supervisor conferiu seis latas no local."
    )
    pagina.get_by_role("button", name="Registrar revisão").click()
    pagina.get_by_role("button", name="Fechar inventário").click()
    expect(pagina.get_by_role("heading", name="Movimentos lançados")).to_be_visible()
    pagina.screenshot(path=PASTA / "fechamento.png", full_page=True)
    navegador.close()
