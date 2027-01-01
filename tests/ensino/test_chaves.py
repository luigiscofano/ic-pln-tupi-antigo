"""Só dados inventados. Nenhuma consulta de rede ou escrita fora do temporário."""
import contextlib
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.ensino import chaves as c

A = ["manga", "", "roupa", "sleeve", ""]
B = ["manga", "", "fruta", "mango", ""]
C = ["bala\u0303o", "Balão", "  objeto ", "", 'aspas " e \t tab\r\nlinha\rfim']
D = ["manga", "", "outra nota", "", ""]


def ler(p):
    return json.loads(p.read_text(encoding="utf-8"))


def tabela(p):
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.reader(f, delimiter="\t"))


class Teste(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name)
        self.fonte = self.raiz / "entrada.tsv"

    def criar(self, linhas, nomes=c.CAMPOS):
        with self.fonte.open("w", encoding="utf-8-sig", newline="") as f:
            out = csv.writer(f, delimiter="\t")
            out.writerow(nomes)
            out.writerows(linhas)

    def rodar(self, dest="v1", base=None, codigo=0, decisoes=None, extras=()):
        pasta = self.raiz / dest
        args = (["atualizar", "--registro", str(base / "registro.json")] if base
                else ["iniciar", "--edicao", "Inventada"])
        if decisoes is not None:
            caminho = self.raiz / "decisoes.json"
            caminho.write_text(json.dumps(decisoes), encoding="utf-8")
            args += ["--decisoes", str(caminho)]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as err:
            resultado = c.main([*args, "--entrada", str(self.fonte), "--saida", str(pasta), *extras])
        self.assertEqual(resultado, codigo, err.getvalue())
        if codigo == 2:
            self.assertEqual(sorted(x.name for x in pasta.iterdir()), ["pendencias.json","relatorio.json"])
        return pasta

    def test_reordena_preserva_ids_homografos_e_celulas(self):
        self.criar([A, B, C])
        fonte = self.fonte.read_bytes()
        p = self.rodar()
        self.assertEqual(fonte, self.fonte.read_bytes())
        h, *rows = tabela(p / "candidatos.tsv")
        self.assertEqual(h, list(c.CABECALHO))
        self.assertEqual([x[:-1] for x in rows], [A, B, C])
        self.assertEqual(len(set(x[-1] for x in rows)), 3)
        self.assertEqual(ler(p / "relatorio.json")["avisos"]["forma_nfc_repetida"], 2)
        self.criar([C, B, A])
        q = self.rodar("v2", p)
        self.assertEqual(tabela(q / "candidatos.tsv")[1:], rows[::-1])
        self.fonte = q / "candidatos.tsv"
        r = self.rodar("v3", q)
        self.assertEqual(self.fonte.read_bytes(), (r / "candidatos.tsv").read_bytes())

    def test_ids_explicitos_iguais_em_conteudo(self):
        self.criar([A+["ref:a"], A+["ref:b"]], c.CABECALHO)
        p = self.rodar()
        self.assertEqual([r[-1] for r in tabela(p/"candidatos.tsv")[1:]], ["ref:a", "ref:b"])
        self.criar([A])
        self.rodar("v2", p, 2)

    def test_sem_fusao_e_resolucao_manual(self):
        self.criar([A, A])
        p = self.rodar(codigo=2)
        dados = ler(p / "pendencias.json")
        self.rodar("sem-preencher", codigo=1, decisoes=dados)
        for i, d in enumerate(dados["decisoes"]):
            d.update(acao="novo", id=f"ex-{i}", motivo=f"Referência fictícia {i}")
        q = self.rodar("conferido", decisoes=dados)
        self.assertEqual(len(ler(q / "registro.json")["itens"]), 2)
        self.rodar("novamente", q, 2)
        self.fonte = q / "candidatos.tsv"
        self.rodar("com-id", q)

    def test_recusa_decisoes_de_outro_arquivo_ou_registro(self):
        self.criar([A])
        p, q = self.rodar(), self.rodar("outra")
        self.criar([D])
        pend = ler(self.rodar("tmp", p, 2) / "pendencias.json")
        pend["decisoes"][0].update(acao="novo", motivo="Outro local")
        self.rodar("troca-base", q, 1, pend)
        self.criar([C])
        self.rodar("troca-entrada", p, 1, pend)

    def test_glosa_revisada_sem_id_e_nova_entrada(self):
        self.criar([A, B])
        p = self.rodar()
        antigo = tabela(p / "candidatos.tsv")[1][-1]
        self.criar([D, B, C])
        x = self.rodar("revisar", p, 2)
        pend = ler(x / "pendencias.json")
        self.assertEqual(len(pend["decisoes"]), 2)
        pend["decisoes"][0].update(acao="vincular", id=antigo, motivo="Mesma referência")
        pend["decisoes"][1].update(acao="novo", motivo="Entrada distinta")
        q = self.rodar("v2", p, 0, pend)
        self.assertEqual(tabela(q / "candidatos.tsv")[1][-1], antigo)
        self.assertEqual(len(ler(q / "registro.json")["itens"]), 3)

    def test_ausentes_inativos_retorno_controlado(self):
        self.criar([A, B])
        p = self.rodar()
        self.criar([B])
        q = self.rodar("v2", p)
        antigo, = ler(q / "relatorio.json")["ausentes_agora"]
        self.assertFalse(ler(q / "registro.json")["itens"][antigo]["ativo"])
        self.criar([A, B])
        r = self.rodar("revisar", q, 2)
        pend = ler(r / "pendencias.json")
        pend["decisoes"][0].update(acao="novo", id=antigo, motivo="Teste")
        self.rodar("indevido", q, 1, pend)
        pend["decisoes"][0].update(acao="vincular")
        s = self.rodar("v3", q, 0, pend)
        self.assertEqual(ler(s / "relatorio.json")["inativos"], 0)

    def test_chave_preservada_em_edicao_e_protegida_contra_trocas(self):
        self.criar([A+["a"], B+["b"]], c.CABECALHO)
        p = self.rodar()
        self.criar([D+["a"], B+["b"]], c.CABECALHO)
        q = self.rodar("v2", p)
        self.assertEqual(tabela(q / "candidatos.tsv")[1], D+["a"])
        self.criar([A+["b"], B+["a"]], c.CABECALHO)
        self.rodar("troca", p, 2)
        self.criar([C+["a"], B+["nova"]], c.CABECALHO)
        self.rodar("duvida", p, 2)

    def test_colisao_entre_explicito_e_reconciliado(self):
        self.criar([A+["a"]], c.CABECALHO)
        p = self.rodar()
        self.criar([A+[""], D+["a"]], c.CABECALHO)
        x = self.rodar("duvida", p, 2)
        pend = ler(x / "pendencias.json")
        pend["decisoes"][0].update(acao="vincular", id="a", motivo="Teste")
        self.rodar("erro", p, 1, pend)

    def test_sem_normalizacao_destrutiva(self):
        outro = ["balão", *C[1:]]
        self.criar([C, outro])
        p = self.rodar()
        self.assertEqual(ler(p/"relatorio.json")["avisos"]["forma_nfc_repetida"], 2)
        self.assertEqual(tabela(p/"candidatos.tsv")[1][0], C[0])
        self.criar([C])
        q = self.rodar("uma")
        self.criar([outro])
        self.rodar("nfc", q, 2)

    def test_cabecalhos_e_linhas_invalidas(self):
        for i, (nomes, linhas) in enumerate([
            (c.CAMPOS[:-1], [A[:-1]]), (c.CAMPOS+("PTBR",), [A+[""]]),
            (c.CAMPOS+("extra",), [A+[""]]), (c.CAMPOS, [A[:-1]]),
            (c.CAMPOS, [A+[""]]), (c.CAMPOS, []), (c.CAMPOS, [[""]*5]),
            (c.CABECALHO, [A+["x"], B+["x"]]), (c.CABECALHO, [A+[" x"]]),
            (c.CABECALHO, [A+[" "]]), (c.CABECALHO, [[""]*5+["x"]])
        ]):
            with self.subTest(i=i):
                self.criar(linhas, nomes)
                self.assertFalse(self.rodar(str(i), codigo=1).exists())

    def test_recusa_sobrescrita_e_registro_adulterado(self):
        self.criar([A])
        p = self.rodar()
        arquivo = p / "registro.json"
        dados = arquivo.read_bytes()
        self.rodar(codigo=1)
        self.assertEqual(arquivo.read_bytes(), dados)
        arquivo.write_bytes(dados.replace(b'Inventada', b'EDITADO'))
        self.assertFalse(self.rodar("invalido", p, 1).exists())
        antes = self.fonte.read_bytes()
        self.rodar(self.fonte.name, codigo=1)
        self.assertEqual(self.fonte.read_bytes(), antes)

    def test_mapa_divergente_ou_com_chave_repetida(self):
        self.criar([A])
        m = self.raiz/"mapa.json"
        for dados in ["{}", '{"pt":"x","pt":"PTBR"}']:
            m.write_text(dados, encoding="utf-8")
            self.rodar(codigo=1, extras=["--mapa", str(m)])

    def test_ignora_so_vazias_e_reordena_colunas(self):
        self.criar([[], [""]*5, A[::-1], ["nota", "", "", "", ""]], c.CAMPOS[::-1])
        p = self.rodar()
        rel = ler(p / "relatorio.json")
        self.assertEqual(rel["vazias_ignoradas"], [2, 3])
        self.assertEqual(rel["avisos"]["lema_ausente"], 1)
        self.assertEqual(tabela(p / "candidatos.tsv")[1][:-1], A)

    @unittest.skipUnless(importlib.util.find_spec("openpyxl"), "Requer openpyxl")
    def test_xlsx_aba_formula_erro_nao_texto(self):
        from openpyxl import Workbook
        w = Workbook()
        s = w.active
        s.title = "Dicionario"
        s.append(c.CAMPOS)
        s.append(A)
        s.append([None]*5)
        s.append(["teste", None, "=1+2", "#N/A"])
        self.fonte = self.raiz/"teste.xlsx"
        w.save(self.fonte)
        antes = self.fonte.read_bytes()
        self.rodar("aba", codigo=1, extras=["--aba","ausente"])
        p = self.rodar(codigo=2)
        dados = ler(p / "pendencias.json")
        dados["decisoes"][0].update(acao="novo", motivo="Preservar literal")
        q = self.rodar("exportar", decisoes=dados)
        self.assertEqual(tabela(q / "candidatos.tsv")[2][2:4], ["=1+2","#N/A"])
        self.assertEqual(self.fonte.read_bytes(), antes)
        self.assertEqual(ler(q / "relatorio.json")["vazias_ignoradas"], [3])
        s["A5"] = 123
        w.save(self.fonte)
        self.rodar("numero", codigo=1)
        w.close()

    @unittest.skipUnless(importlib.util.find_spec("openpyxl"), "Requer openpyxl")
    def test_xlsx_6951_linhas_incluindo_cabecalho(self):
        from openpyxl import Workbook
        livro = Workbook(write_only=True)
        aba = livro.create_sheet("Dicionario")
        aba.append(c.CAMPOS)
        for i in range(6950):
            aba.append(["teste", None, f"glosa {i}", None, None])
        self.fonte = self.raiz/"ficticia.xlsx"
        livro.save(self.fonte)
        livro.close()
        original = self.fonte.read_bytes()
        p = self.rodar()
        registros = tabela(p / "candidatos.tsv")
        self.assertEqual(len(registros), 6951)
        self.assertEqual(len({r[-1] for r in registros[1:]}), 6950)
        self.assertEqual(registros[-1][:-1], ["teste", "", "glosa 6949", "", ""])
        self.assertEqual(original, self.fonte.read_bytes())

    def test_assinatura_de_lote_e_decisoes_duplicadas(self):
        self.criar([A, A])
        pend = ler(self.rodar(codigo=2) / "pendencias.json")
        pend["decisoes"][0].update(acao="novo", motivo="Primeiro")
        pend["decisoes"][1] = pend["decisoes"][0].copy()
        self.assertFalse(self.rodar("duplicada", codigo=1, decisoes=pend).exists())

    def test_tsv_invalido(self):
        for i, invalido in enumerate([b"\xff", b'"aspas abertas', b'abc\x00']):
            self.fonte.write_bytes(("\t".join(c.CAMPOS)+"\n").encode() + invalido + b"\t1\t2\t3\t4")
            self.assertFalse(self.rodar(f"invalido-{i}", codigo=1).exists())

    @unittest.skipUnless(importlib.util.find_spec("openpyxl"), "Requer openpyxl")
    def test_cotejo_literal_com_espelho(self):
        from openpyxl import Workbook
        w = Workbook()
        w.active.title = "Dicionario"
        w.active.append(c.CAMPOS)
        w.active.append(["fictício", "", "=exemplo", "", ""])
        w.active.append(A)
        self.fonte = self.raiz / "tabela.xlsx"
        w.save(self.fonte)
        w.close()
        espelho = self.raiz / "espelho.xlsx"
        args = ["--espelho", str(espelho)]
        v = Workbook()
        s = v.active
        s.title = "Originais"
        s.append(["Inicial", *c.CAMPOS])
        s.append([2, "fictício", "", "=exemplo", "", ""])
        s.append([3, *A])
        v.save(espelho)
        self.rodar("outra-formula", codigo=1, extras=args)
        s["D2"].data_type = "s"
        s["B3"] = "outra"
        v.save(espelho)
        self.rodar("divergente", codigo=1, extras=args)
        s["B3"] = A[0]
        v.save(espelho)
        v.close()
        p = self.rodar("conferido", extras=args)
        self.assertEqual(tabela(p/"candidatos.tsv")[1][2], "=exemplo")
        rel = ler(p/"relatorio.json")
        self.assertEqual(rel["avisos"]["literal_conferido_no_espelho"], 1)
        self.assertEqual(rel["espelho_sha256"], hashlib.sha256(espelho.read_bytes()).hexdigest())

    def test_cli_real_6950_ficticios(self):
        repo = Path(__file__).resolve().parents[2]
        mapa = repo / "conteudo/ensino/fontes/carvalho-navarro-mapa.json"
        linhas = [A, B, C, ["teste", "", "=1+1", "", ""]] + [
            ["fictício", "", f"exemplo {i}", "", ""] for i in range(6946)]
        anterior = None
        for i in range(2):
            self.criar(linhas)
            p = self.rodar(str(i), anterior, extras=["--mapa", str(mapa)])
            tsv, saida = p/"candidatos.tsv", p/"importado.json"
            proc = subprocess.run([sys.executable, str(repo/"scripts/ensino/preparar.py"),
                "import-tsv", "--input", str(tsv), "--column-map", str(mapa),
                "--source-id", "carvalho-navarro", "--output", str(saida)],
                capture_output=True, text=True, cwd=self.raiz)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            resultado = ler(saida)
            self.assertEqual(resultado["inputSha256"], hashlib.sha256(tsv.read_bytes()).hexdigest())
            itens = resultado["candidates"]
            self.assertEqual(len(itens), 6950)
            self.assertEqual(len({x["id"] for x in itens}), 6950)
            self.assertEqual({x["status"] for x in itens}, {"candidato"})
            por_id = {x["entryKey"]: x for x in itens}
            for row in tabela(tsv)[1:]:
                x = por_id[row[-1]]
                self.assertEqual(x["rawCells"], dict(zip(c.CABECALHO, row)))
                self.assertEqual(x["id"], "carvalho-navarro-" + c.resumo(row[-1])[:20])
            if anterior:
                self.assertEqual(itens, ler(anterior/"importado.json")["candidates"])
            anterior = p
            linhas.reverse()


if __name__ == "__main__":
    unittest.main()
