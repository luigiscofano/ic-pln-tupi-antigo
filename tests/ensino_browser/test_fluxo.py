"""Aceite pelo navegador, com o mesmo pacote gerado que o usuário abrirá."""
import functools
import json
import os
from pathlib import Path
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "apps" / "ensino-web"
DIST = APP / "dist"
CAPTURES = ROOT / "docs" / "ensino" / "imagens"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


class FluxoDeEnsino(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (DIST / "index.html").is_file():
            raise RuntimeError("Execute npm run build no app antes dos testes de navegador.")
        cls.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            functools.partial(QuietHandler, directory=APP),
        )
        cls.addClassCleanup(cls.server.server_close)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.shutdown)
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/dist/"
        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        cls.browser = cls.playwright.chromium.launch(
            executable_path=os.environ.get("CHROMIUM_PATH") or None
        )
        cls.addClassCleanup(cls.browser.close)
        cls.lesson = json.loads((DIST / "public" / "conteudo.json").read_text(encoding="utf-8"))["lessons"][0]

    def abrir(self, width, height, *, touch=False):
        context = self.browser.new_context(
            viewport={"width": width, "height": height}, has_touch=touch,
            is_mobile=touch, reduced_motion="reduce",
        )
        self.addCleanup(context.close)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
        page.goto(self.url)
        expect(page.get_by_role("button", name="Começar", exact=True).or_(
            page.get_by_role("link", name="Começar", exact=True))).to_be_visible()
        return page, errors

    def acionar(self, page, name):
        page.get_by_role("button", name=name, exact=True).or_(
            page.get_by_role("link", name=name, exact=True)
        ).click()

    def iniciar(self, page):
        for action in ("Começar", "Abrir lição", "Iniciar lição"):
            self.acionar(page, action)
        expect(page.get_by_test_id("progress")).to_be_visible()

    def marcar(self, page, exercise, wrong=False):
        if exercise["type"] == "choice":
            answer = exercise["answer"][0]
            if wrong:
                answer = next(i["id"] for i in exercise["items"] if i["id"] != answer)
            page.locator(f'[data-testid="option"][data-option-id="{answer}"]').click()
        else:
            sequence = exercise["answer"]
            if wrong:
                sequence = list(reversed(sequence))
            for token_id in sequence:
                page.locator(f'[data-testid="token-available"][data-option-id="{token_id}"]').click()
        self.acionar(page, "Verificar")
        expect(page.get_by_test_id("feedback")).to_be_visible()

    def test_fluxo_desktop(self):
        page, errors = self.abrir(1440, 1000)
        self.iniciar(page)
        if os.environ.get("ENSINO_CAPTURAS") == "1":
            CAPTURES.mkdir(parents=True, exist_ok=True)
            page.mouse.move(1, 1)
            page.screenshot(path=str(CAPTURES / "licao-desktop.png"), full_page=True)
        page.get_by_text("Ver fonte", exact=True).click()
        expect(page.get_by_test_id("source")).to_be_visible()
        page.get_by_text("Ver fonte", exact=True).click()
        self.marcar(page, self.lesson["exercises"][0], wrong=True)
        self.acionar(page, "Tentar novamente")
        for index, exercise in enumerate(self.lesson["exercises"]):
            self.marcar(page, exercise)
            self.acionar(page, "Ver resultado" if index == len(self.lesson["exercises"]) - 1 else "Próximo exercício")
        expect(page.get_by_test_id("result")).to_be_visible()
        page.reload()
        expect(page.get_by_test_id("result")).to_be_visible()
        self.acionar(page, "Praticar novamente")
        expect(page.get_by_test_id("progress")).to_be_visible()
        self.assertFalse(errors, errors)

    def test_retoma_no_celular_e_confere_larguras(self):
        for width in (320, 390, 768):
            with self.subTest(width=width):
                page, errors = self.abrir(width, 844, touch=True)
                self.iniciar(page)
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"))
                if width == 390 and os.environ.get("ENSINO_CAPTURAS") == "1":
                    CAPTURES.mkdir(parents=True, exist_ok=True)
                    page.screenshot(path=str(CAPTURES / "licao-celular.png"), full_page=True)
                exercise = self.lesson["exercises"][0]
                self.marcar(page, exercise)
                self.acionar(page, "Próximo exercício")
                expect(page.get_by_text(self.lesson["exercises"][1]["prompt"], exact=True)).to_be_visible()
                current_url = page.url
                page.reload()
                self.assertEqual(page.url, current_url)
                expect(page.get_by_text(self.lesson["exercises"][1]["prompt"], exact=True)).to_be_visible()
                self.assertFalse(errors, errors)

    def test_teclado_e_movimento_reduzido(self):
        page, errors = self.abrir(1280, 850)
        start = page.get_by_role("button", name="Começar", exact=True).or_(
            page.get_by_role("link", name="Começar", exact=True))
        start.focus()
        page.keyboard.press("Enter")
        self.acionar(page, "Abrir lição")
        self.acionar(page, "Iniciar lição")
        option = page.get_by_test_id("option").first
        option.focus()
        page.keyboard.press("Enter")
        page.get_by_role("button", name="Verificar", exact=True).focus()
        page.keyboard.press("Enter")
        expect(page.get_by_test_id("feedback")).to_be_visible()
        self.assertTrue(page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches"))
        self.assertFalse(errors, errors)

    def test_navegacao_persistente_e_foco_ao_escolher(self):
        page, errors = self.abrir(320, 844, touch=True)
        page.locator("header nav").evaluate(
            "(nav) => { window.navDoInicio = nav; }"
        )
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"))
        self.iniciar(page)
        self.assertTrue(page.locator("header nav").evaluate("(nav) => nav === window.navDoInicio"))
        option = page.get_by_test_id("option").first
        option.focus()
        page.keyboard.press("Enter")
        expect(option).to_be_focused()
        expect(option).to_have_attribute("aria-pressed", "true")
        expect(page.get_by_role("button", name="Verificar", exact=True)).to_be_enabled()
        self.assertFalse(errors, errors)

    def test_zerar_progresso_sem_tocar_outros_dados(self):
        page, errors = self.abrir(390, 844, touch=True)
        self.iniciar(page)
        page.evaluate("localStorage.setItem('preferencia-outro-app', 'manter')")
        self.marcar(page, self.lesson["exercises"][0])
        self.acionar(page, "Próximo exercício")
        page.get_by_role("link", name="Lições", exact=True).click()
        page.get_by_text("Gerenciar progresso local", exact=True).click()
        self.acionar(page, "Redefinir progresso")
        expect(page.get_by_role("dialog")).to_be_visible()
        self.acionar(page, "Cancelar")
        expect(page.get_by_role("link", name="Continuar", exact=True)).to_be_visible()
        self.acionar(page, "Redefinir progresso")
        self.acionar(page, "Redefinir")
        expect(page.get_by_role("link", name="Abrir lição", exact=True)).to_be_visible()
        self.assertEqual(page.evaluate("localStorage.getItem('preferencia-outro-app')"), "manter")
        self.assertFalse(errors, errors)

    @unittest.skipUnless(os.environ.get("AXE_JS"), "AXE_JS não configurado")
    def test_auditoria_automatizada_wcag(self):
        for width in (390, 1440):
            with self.subTest(width=width):
                page, errors = self.abrir(width, 900, touch=width == 390)
                self.iniciar(page)
                page.get_by_text("Ver fonte", exact=True).click()
                self.marcar(page, self.lesson["exercises"][0])
                page.add_script_tag(path=os.environ["AXE_JS"])
                violations = page.evaluate("""async () => (await axe.run({
                    runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']}
                })).violations.map(({id, nodes}) => ({id, targets: nodes.map(n => n.target)}))""")
                self.assertFalse(violations, violations)
                self.assertFalse(errors, errors)

    def test_pacote_com_latencia_e_falha_recuperavel(self):
        context = self.browser.new_context()
        self.addCleanup(context.close)
        page = context.new_page()
        requests = 0

        def atrasar(route):
            import time
            nonlocal requests
            requests += 1
            time.sleep(0.35)
            if requests == 1:
                route.fulfill(status=503, body="Indisponível")
            else:
                route.continue_()

        page.route("**/public/conteudo.json", atrasar)
        page.goto(self.url)
        expect(page.get_by_text("Não foi possível carregar o conteúdo", exact=False)).to_be_visible()
        page.reload()
        expect(page.get_by_role("link", name="Começar", exact=True)).to_be_visible()
        self.assertEqual(requests, 2)
