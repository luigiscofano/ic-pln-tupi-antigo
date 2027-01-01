"""Integra o painel documental à suíte de navegador já existente no projeto."""

import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from tupi.pesquisa.painel import gerar_painel
from tupi.pesquisa.revisao import anotacoes, reconstruir


class PainelTest(unittest.TestCase):
    def test_salvar_reabrir_e_conferir_paginas(self):
        documento = {
            "fonte": "sintetica",
            "intervalo": [1, 2],
            "corte": None,
            "sem_texto": [],
            "linhas": [
                {
                    "pagina": pagina,
                    "local": f"{pagina}:1:1",
                    "texto": f"Texto {pagina} </script>",
                    "borda": True,
                }
                for pagina in (1, 2)
            ],
        }
        with TemporaryDirectory() as pasta, sync_playwright() as navegador:
            painel = Path(pasta) / "painel.html"
            revisao = Path(pasta) / "revisao.json"
            gerar_painel(documento, painel)
            chromium = navegador.chromium.launch(
                executable_path=os.environ.get("CHROMIUM_PATH") or None
            )
            pagina = chromium.new_page(viewport={"width": 390, "height": 844})
            pagina.goto(painel.as_uri())
            expect(pagina.locator(".leitura")).to_have_text("Texto 1 </script>")
            pagina.locator("article select").select_option("inicio")
            pagina.locator("#avancar").click()
            pagina.locator("article select").select_option("continuar")
            pagina.locator("article input").fill("Transcrição")
            with pagina.expect_download() as download:
                pagina.locator("#salvar").click()
            download.value.save_as(revisao)
            pagina.reload()
            pagina.locator("#arquivo").set_input_files(revisao)
            expect(pagina.locator("#total")).to_have_text("2 de 2 classificadas")
            self.assertLessEqual(pagina.evaluate("document.body.scrollWidth"), 390)
            chromium.close()

            dados = json.loads(revisao.read_text(encoding="utf-8"))
            grupos = reconstruir(documento, anotacoes(documento, dados))
            self.assertEqual(grupos[0]["fragmentos"][1]["transcricao"], "Transcrição")
