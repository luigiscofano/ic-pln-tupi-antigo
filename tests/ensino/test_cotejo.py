"""Uma rodada inteiramente fictícia, inclusive os dois homógrafos."""
from contextlib import redirect_stderr, redirect_stdout
import csv
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts.ensino import chaves, cotejo


def escrever(p, linhas):
    with p.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f, delimiter="\t").writerows(linhas)


class CotejoTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.a = ["manga", "", "fruta", "", "nota\treservada", "teste-a"]
        self.b = ["manga", "", "", "", "glosa editorial\nem separado", "teste-b"]
        self.c = ["dúvida", "", "sinal", "", "", "teste-c"]
        self.analise = [
            ["id", "linha", "pdf", "estado", "lema", "glosa_fonte", "pergunta"],
            ["teste-b", "3", "10", "candidato", "manga", "", ""],
            ["teste-c", "4", "10", "revisão humana", "", "sinal", "Qual sinal?"],
        ]
        self.fila = [
            [chaves.CHAVE, "linha", "pagina_pdf", "glosa_fonte", "decisao_em_aberto"],
            ["teste-c", "4", "10", "sinal", "Qual sinal?"],
        ]
        self.iniciar("original", [self.a, self.b, self.c])
        self.iniciar("anterior", [self.a])
        self.atualizar([self.b, self.a])

    def gerar(self, nome, linhas, parametros, esperado=0):
        entrada = self.dir / "dados.tsv"
        escrever(entrada, [chaves.CABECALHO, *linhas])
        with redirect_stdout(io.StringIO()):
            rc = chaves.main([*parametros, "--entrada", str(entrada),
                              "--saida", str(self.dir / nome)])
        self.assertEqual(rc, esperado)

    def iniciar(self, nome, linhas):
        self.gerar(nome, linhas, ["iniciar", "--edicao", "Oficina"])

    def atualizar(self, linhas, nome="atual"):
        params = ["atualizar", "--registro", str(self.dir / "anterior/registro.json")]
        self.gerar(nome + "-fila", linhas, params, 2)
        p = self.dir / (nome + "-fila") / "pendencias.json"
        modelo = chaves.ler_json(p)
        for item in modelo["decisoes"]:
            item["motivo"] = "Vínculo fictício"
        d = self.dir / "decisoes.json"
        d.write_text(json.dumps(modelo), encoding="utf-8")
        self.gerar(nome, linhas, params + ["--decisoes", str(d)])

    def verificar(self, valido=False, atual="atual"):
        escrever(self.dir / "adicoes", [chaves.CABECALHO, self.b])
        escrever(self.dir / "pendentes", self.fila)
        escrever(self.dir / "analise", self.analise)
        args = []
        for nome in ("original", "anterior", "atual", "adicoes", "pendentes", "analise"):
            args.extend(["--" + nome, str(self.dir / (atual if nome == "atual" else nome))])
        saida, erro = io.StringIO(), io.StringIO()
        with redirect_stdout(saida), redirect_stderr(erro):
            rc = cotejo.main(args)
        self.assertEqual(rc, 0 if valido else 1)
        for texto in ("manga", "teste-b", "reservada", str(self.dir)):
            self.assertNotIn(texto, saida.getvalue() + erro.getvalue())
        if valido:
            return json.loads(saida.getvalue())
        self.assertEqual(saida.getvalue(), "")
        self.assertIn("inválido", erro.getvalue())

    def test_somente_totais_com_homografos_reordenados(self):
        self.assertEqual(self.verificar(True),
                         dict(analisados=2, anteriores_intactos=1, reincorporados=1,
                              pendentes=1, candidatos=2, celulas_conferidas=12))

    def test_troca_de_linha_original(self):
        self.analise[1][1] = "2"
        self.verificar()

    def test_duplicata_na_analise(self):
        self.analise.append(self.analise[1])
        self.verificar()

    def test_pendencia_incorporada(self):
        self.atualizar([self.a, self.b, self.c], "com-pendente")
        self.verificar(atual="com-pendente")

    def test_fila_incompleta(self):
        self.fila.pop()
        self.verificar()

    def test_fila_de_outra_pagina(self):
        self.fila[1][2] = "12"
        self.verificar()

    def test_alteracao_indevida_de_registro_anterior(self):
        self.atualizar([self.b, ["manga", "", "editado", "", "", "teste-a"]], "editado")
        self.verificar(atual="editado")

    def test_glosa_editorial_na_fonte(self):
        self.analise[1][5] = "interpretação"
        self.verificar()

    def test_registro_sem_ancestral(self):
        self.iniciar("outra", [self.b, self.a])
        self.verificar(atual="outra")

    def test_tsv_modificado_apos_registro(self):
        escrever(self.dir / "atual/candidatos.tsv", [chaves.CABECALHO, self.a, self.b])
        self.verificar()

    def test_aprovacao_indevida(self):
        importar = cotejo.preparar.import_sheet

        def adulterar(*args):
            lote = importar(*args)
            lote[0]["status"] = "aprovado"
            return lote

        with patch.object(cotejo.preparar, "import_sheet", adulterar):
            self.verificar()
