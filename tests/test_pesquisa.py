"""Regressões sintéticas do laboratório. Nenhum dado privado é necessário."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from openpyxl import Workbook

from tupi.pesquisa.cotejo import comparar
from tupi.pesquisa.curadoria import selecionar
from tupi.pesquisa.experimento import apurar, cegar
from tupi.pesquisa.fila import gerar_fila
from tupi.pesquisa.fontes import importar, ler_json
from tupi.pesquisa.lexico import consultar, criar_indice, preparar
from tupi.pesquisa.paginas import extrair_linhas, propor
from tupi.pesquisa.painel import gerar_painel
from tupi.pesquisa.revisao import anotacoes, avaliar, identificacao, reconstruir

RAIZ = Path(__file__).resolve().parents[1]
EXEMPLOS = RAIZ / "exemplos/pesquisa"


def linha(local, texto):
    return {
        "local": local,
        "pagina": int(local.split(":")[0]),
        "texto": texto,
        "proposta": propor(texto),
        "borda": True,
    }


def sentido(**mudancas):
    return {
        "id": "1",
        "lema": "G̃-A",
        "glosa": "teste duplo",
        "classe": "teste",
        "fonte": "sintética",
        "local": "p. 1",
        "revisao": "simulação",
        "variedade": "tpn",
        "status": "revisado",
        "uso_local": True,
        **mudancas,
    }


class PaginasTest(unittest.TestCase):
    def setUp(self):
        self.documento = {
            "fonte": "sintética",
            "intervalo": [1, 2],
            "corte": None,
            "sem_texto": [],
            "linhas": [
                linha("1:1:1", "Ã. Prefixo: teste-"),
                linha("2:1:1", "GUIA. Cabeçalho"),
                linha("2:1:2", "continuação"),
            ],
        }
        self.revisao = {
            **identificacao(self.documento),
            "decisoes": [
                {"local": item["local"], "texto": item["texto"], "acao": acao}
                for item, acao in zip(
                    self.documento["linhas"],
                    ["inicio", "ignorar", "continuar"],
                    strict=True,
                )
            ],
        }

    def test_ordem_de_duas_colunas_e_caixa(self):
        pagina = ElementTree.fromstring("""
            <page width="100">
              <line xMin="70" xMax="90" yMin="2" yMax="4"><word>C</word></line>
              <line xMin="8" xMax="60" yMin="7" yMax="8"><word>B</word></line>
              <line xMin="9" xMax="20" yMin="5" yMax="6"><word>A</word></line>
            </page>
        """)
        itens = extrair_linhas(pagina, 0.5)
        self.assertEqual([i["texto"] for i in itens], ["A", "B", "C"])
        self.assertEqual(itens[-1]["coluna"], 2)
        self.assertTrue(itens[1]["cruza_corte"])
        self.assertEqual(itens[0]["caixa"], [9, 5, 20, 6])

    def test_continuacao_explicita_preserva_hifen_e_origem(self):
        decisoes = anotacoes(self.documento, self.revisao)
        grupo, = reconstruir(self.documento, decisoes)
        partes = grupo["fragmentos"]
        self.assertEqual([p["pagina"] for p in partes], [1, 2])
        self.assertTrue(partes[0]["texto"].endswith("-"))
        self.assertEqual(partes[0]["proposta"]["classe"], "Prefixo")

    def test_lacuna_bloqueia_juncao(self):
        del self.revisao["decisoes"][1]
        with self.assertRaises(ValueError):
            reconstruir(self.documento, anotacoes(self.documento, self.revisao))

    def test_revisao_de_outra_versao(self):
        self.revisao["fonte"] = "errada"
        with self.assertRaises(ValueError):
            anotacoes(self.documento, self.revisao)

    def test_sem_referencia_sem_metrica(self):
        relatorio = avaliar(self.documento, {})
        self.assertIsNone(relatorio["cer_nfc"])
        self.assertIsNone(relatorio["f1_inicios"])

    def test_f1_nfc_e_diacritico(self):
        anotadas = anotacoes(self.documento, self.revisao)
        anotadas["1:1:1"]["referencia"] = "A\u0303. Prefixo: teste-"
        relatorio = avaliar(self.documento, anotadas)
        self.assertAlmostEqual(relatorio["f1_inicios"], 2 / 3)
        self.assertEqual(relatorio["cer_nfc"], 0)
        self.assertEqual(relatorio["exatidao_linhas_com_diacritico"], 1)

    def test_palavra_sem_acento_nao_corresponde(self):
        itens = [{"id": "1", "lemma_nfc": "A"}]
        resultado = comparar(itens, self.documento)
        self.assertEqual(resultado["contagem"], {"sem_coincidencia": 1})

    def test_hifen_so_sugere(self):
        self.documento["linhas"] = [linha("1:1:1", "A- B. Teste")]
        itens = [{"id": "1", "lemma_nfc": "A-B"}]
        candidato, = comparar(itens, self.documento)["candidatos"]
        self.assertFalse(candidato["pagina_confirmada"])
        self.assertEqual(candidato["estado"], "espacos_no_hifen")

    def test_fila_escapa_ids_e_omite_verbetes(self):
        itens = [{"id": "<script>", "lemma_nfc": "palavra reservada"}]
        auditoria = {
            "sha256": "teste",
            "alerts": [{"id": "<script>", "flags": ["missing_pt"]}],
            "por_alerta": {"missing_pt": 1},
        }
        with TemporaryDirectory() as pasta:
            destino = Path(pasta) / "fila.html"
            cotejo = comparar(itens, self.documento)
            gerar_fila(itens, auditoria, cotejo, destino)
            html = destino.read_text(encoding="utf-8")
            self.assertIn("&lt;script&gt;", html)
            self.assertNotIn("palavra reservada", html)

    def test_painel_nao_injeta_html(self):
        ataque = "</script><script>alert(1)</script>"
        self.documento["linhas"] = [linha("1:1:1", ataque)]
        with TemporaryDirectory() as pasta:
            pagina = Path(pasta) / "revisar.html"
            gerar_painel(self.documento, pagina)
            self.assertNotIn(ataque, pagina.read_text(encoding="utf-8"))


class TraducaoTest(unittest.TestCase):
    def test_maior_expressao_e_homografos(self):
        sentidos = [sentido(), sentido(id="2"), sentido(id="3", glosa="teste")]
        indice = criar_indice(sentidos, "pt-tpn")
        resultado = consultar("teste duplo, fim", indice)
        self.assertEqual(len(resultado["ocorrencias"][0]["sentidos"]), 2)
        self.assertEqual(resultado["ausentes"], ["fim"])
        self.assertEqual(resultado["cobertura"], 2 / 3)

    def test_marca_combinante_e_variante(self):
        indice = criar_indice([sentido(variantes=["FÊ"])], "tpn-pt")
        resultado = consultar("g̃-a G-A fê", indice)
        self.assertEqual(resultado["ausentes"], ["g-a"])

    def test_rejeita_pendencias_e_outras_variedades(self):
        for item in (sentido(uso_local=False), sentido(variedade="yrl"),
                     sentido(status="pendente")):
            with self.assertRaises(ValueError):
                criar_indice([item], "pt-tpn")

    def test_sem_vazamento_de_referencia(self):
        casos = [{"id": "t", "frase": "G̃-A", "referencia": "SEGREDO"}]
        tarefas = preparar({"sentidos": [sentido()]}, casos, "tpn-pt")
        self.assertNotIn("SEGREDO", str(tarefas))
        self.assertFalse(tarefas[0]["apoio"])
        self.assertTrue(tarefas[1]["apoio"])

    def test_rejeita_notas_ausentes(self):
        respostas = ler_json(EXEMPLOS / "respostas.json")
        tarefas = [{**r, "direcao": "tpn-pt", "frase": "x"} for r in respostas]
        ficha, chave = cegar(tarefas, respostas, 11)
        with self.assertRaises(ValueError):
            apurar(chave, ficha)
        with self.assertRaises(ValueError):
            cegar(tarefas, respostas[:-1], 11)


class ArquivosTest(unittest.TestCase):
    def test_formula_preservada_e_bloqueada(self):
        with TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "base.xlsx"
            livro = Workbook()
            aba = livro.active
            aba.append(["PTBR", "ENUS", "TUPI O.N.", "TUPI O.O.", "EXPLICAÇÃO PTBR"])
            aba.append(["=1+1", None, "Aa", "A", "teste"])
            livro.save(caminho)
            registros, auditoria = importar(caminho, aba.title)
            registro, = registros
            self.assertEqual(registro["pt_raw"], "=1+1")
            self.assertIsNone(registro["page"])
            self.assertEqual(auditoria["por_alerta"]["formula_or_error"], 1)
            dados = caminho.with_suffix(".jsonl")
            dados.write_text(json.dumps(registro), encoding="utf-8")
            with self.assertRaises(ValueError):
                selecionar(dados, [{"registro": registro["id"]}])

    def test_rodada_completa(self):
        with TemporaryDirectory() as pasta:
            raiz = Path(pasta)

            def rodar(nome, *args):
                saida = raiz / nome
                subprocess.run(
                    [sys.executable, "-m", "tupi.pesquisa", nome, *args,
                     "--saida", saida],
                    cwd=RAIZ,
                    check=True,
                    capture_output=True,
                )
                return saida

            base = rodar("base", RAIZ / "data/demo.tsv")
            selecao = rodar(
                "selecionar", base / "registros.jsonl", EXEMPLOS / "escolhas.json"
            )
            lote = rodar(
                "preparar", selecao / "lexico.json", EXEMPLOS / "casos.json",
                "--direcao", "tpn-pt",
            )
            avaliacao = rodar(
                "cegar", lote / "tarefas.json", EXEMPLOS / "respostas.json",
                "--semente", "42",
            )
            ficha = ler_json(avaliacao / "ficha.json")
            for item in ficha:
                self.assertNotIn("grupo", item)
                item["nota"] = 3
            notas = raiz / "notas.json"
            notas.write_text(json.dumps(ficha), encoding="utf-8")
            final = rodar("apurar", avaliacao / "chave.json", notas)
            self.assertEqual(ler_json(final / "resultado.json")["diferenca_pp"], 0)
