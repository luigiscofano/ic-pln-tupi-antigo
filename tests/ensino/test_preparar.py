"""Regressões do pipeline: rastreabilidade, revisão e separação da demo."""
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from scripts.ensino import preparar as app


def history(item, table):
    return [{
        "id": f"r-{table}-{item['id']}-{i}", "table": table, "itemId": item["id"], "version": i,
        "status": status, "contentDigest": app.digest(item), "date": f"2026-01-0{i}",
        "role": "revisor de teste", "justification": "Validação estrutural com fixture sintética",
        "reference": "registro fictício de teste, não constitui aprovação linguística",
    } for i, status in enumerate(("candidato", "em_revisao", "aprovado"), 1)]


class AcervoTest(unittest.TestCase):
    def setUp(self):
        self.demo = app.read_json(app.FIXTURE)

    def official_structure_only(self):
        """Simula a decisão para testar a regra, sem gravar dados aprovados fictícios."""
        fixture = deepcopy(self.demo)
        fixture["purpose"] = "official"
        fixture["sources"][0].update(rights="distribuivel", pin="a"*40, license="Licença hipotética",
                                     url="https://example.org/source", attribution="Teste automatizado")
        for ex in fixture["examples"]:
            ex.update(teaching=ex["raw"], reviewedTranslation="Glosa de teste",
                      url=f"https://example.org/source#{ex['externalId']}")
        for table in app.CONTENT_TABLES:
            fixture["reviews"].extend(review for item in fixture[table] for review in history(item, table))
        return fixture

    def test_demo_has_version_three_types_and_no_historical_data(self):
        result = app.to_runtime(self.demo, "demo")
        self.assertEqual(result["mode"], "demo")
        self.assertEqual(len(result["lessons"]), 1)
        self.assertEqual(len(result["lessons"][0]["exercises"]), 6)
        self.assertEqual({exercise["intent"] for exercise in result["lessons"][0]["exercises"]},
                         {"recognition", "ordering", "interpretation"})
        self.assertNotIn("tudet", str(result))
        self.assertFalse(any("url" in source for source in result["sources"]))

    def test_demonstration_cannot_be_called_official(self):
        with self.assertRaisesRegex(app.Invalid, "propósito"):
            app.to_runtime(self.demo, "official")

    def test_ids_and_references(self):
        self.demo["lemmas"].append(deepcopy(self.demo["lemmas"][0]))
        with self.assertRaisesRegex(app.Invalid, "IDs repetidos"):
            app.validate(self.demo)
        self.demo["lemmas"].pop()
        self.demo["exercises"][0]["sourceIds"] = ["nao-existe"]
        with self.assertRaisesRegex(app.Invalid, "referência ausente"):
            app.validate(self.demo)

    def test_no_prerequisite_cycles(self):
        self.demo["lessons"][0]["prerequisiteIds"] = ["aula-01"]
        with self.assertRaisesRegex(app.Invalid, "ciclo"):
            app.validate(self.demo)

    def test_preserves_nfc_unicode_and_homographs(self):
        item = self.demo["lemmas"][0]
        item.update(raw="a\u0303β’", nfc="ãβ’")
        twin = dict(item, id="outro-verbete")
        self.demo["lemmas"].append(twin)
        app.validate(self.demo)
        self.assertEqual(item["raw"], "a\u0303β’")
        self.assertEqual(app.audit(self.demo)["potential_homographs"]["grupos de possíveis homógrafos (pt-BR)"], 1)
        item["nfc"] = "aβ"
        with self.assertRaisesRegex(app.Invalid, "cópia NFC"):
            app.validate(self.demo)

    def test_distinct_options_but_order_may_repeat_form(self):
        option = self.demo["exercises"][0]
        option["items"][1]["text"] = option["items"][0]["text"]
        with self.assertRaisesRegex(app.Invalid, "indistinguíveis"):
            app.validate(self.demo)
        option["items"][1]["text"] = "Floresta"
        order = self.demo["exercises"][2]
        order["items"][1]["text"] = order["items"][0]["text"]
        app.validate(self.demo)
        order["answer"] = order["answer"][:-1]
        with self.assertRaisesRegex(app.Invalid, "todos os tokens"):
            app.validate(self.demo)

    def test_official_contains_deep_source_citations_after_gate_passes(self):
        fixture = self.official_structure_only()
        result = app.to_runtime(fixture, "official")
        citations = [s for s in result["sources"] if s["id"].startswith("cit-")]
        self.assertEqual(len(citations), 3)
        self.assertTrue(all(s["url"].startswith("https://example.org/source#") for s in citations))
        self.assertTrue(any("cit-" in key for key in result["lessons"][0]["exercises"][2]["sourceIds"]))

    def test_unresolved_rights_and_missing_review_block_release(self):
        fixture = self.official_structure_only()
        fixture["sources"][0]["rights"] = "pendente"
        with self.assertRaisesRegex(app.Invalid, "direitos não resolvidos"):
            app.to_runtime(fixture, "official")
        fixture["sources"][0]["rights"] = "distribuivel"
        fixture["reviews"] = [r for r in fixture["reviews"] if r["id"] != "r-examples-ex-rio-3"]
        with self.assertRaisesRegex(app.Invalid, "revisão pendente: ex-rio"):
            app.to_runtime(fixture, "official")

    def test_changes_invalidate_approval_and_invalid_transitions_fail(self):
        fixture = self.official_structure_only()
        fixture["exercises"][0]["feedback"] = "Texto alterado"
        with self.assertRaisesRegex(app.Invalid, "alterado após aprovação"):
            app.validate(fixture)
        fixture = self.official_structure_only()
        fixture["reviews"][0]["status"] = "aprovado"
        with self.assertRaisesRegex(app.Invalid, "transição"):
            app.validate(fixture)

    def test_missing_source_license_unpinned_source_and_invalid_date(self):
        fixture = self.official_structure_only()
        source = fixture["sources"][0]
        del source["license"]
        with self.assertRaisesRegex(app.Invalid, "falta licença"):
            app.validate(fixture)
        source["license"] = "Licença hipotética"
        source["pin"] = "main"
        with self.assertRaisesRegex(app.Invalid, "commit completo"):
            app.validate(fixture)
        source["pin"] = "a"*40
        fixture["reviews"][0]["date"] = "2026-02-30"
        with self.assertRaisesRegex(app.Invalid, "date"):
            app.validate(fixture)

    def test_audit_is_explicit_and_deterministic(self):
        with TemporaryDirectory() as base:
            base = Path(base)
            report = app.audit(self.demo)
            self.assertEqual(report["totals"]["lemmas"], 6)
            self.assertEqual(report["funil"]["nos_exercicios_da_demo"], 6)
            self.assertEqual(report["funil"]["exercicios_em_licoes_oficiais_elegiveis"], 0)
            self.assertEqual(report["funil"]["elegiveis_por_direitos"], 0)
            self.assertEqual(report["example_field_counts"]["reviewedTranslation"], {"nonempty":0,"empty":3,"total":3})
            app.write_reports(base/"first", report)
            app.write_reports(base/"second", report)
            for first in (base/"first").iterdir():
                self.assertEqual(first.read_bytes(), (base/"second"/first.name).read_bytes())

    def test_build_cli_is_reproducible_and_fails_closed(self):
        with TemporaryDirectory() as base:
            base = Path(base)
            cli = [sys.executable, "scripts/ensino/preparar.py", "build"]
            first, second, blocked = (base/name for name in ("first.json","second.json","blocked.json"))
            for path in (first,second):
                subprocess.run([*cli,"--output",str(path)],cwd=app.ROOT,check=True,capture_output=True)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(first.read_bytes(), app.DEFAULT_OUTPUT.read_bytes())
            result = subprocess.run([*cli,"--mode","official","--output",str(blocked)],cwd=app.ROOT,capture_output=True)
            self.assertEqual(result.returncode,1)
            self.assertFalse(blocked.exists())


class ImportsTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def test_tsv_preserves_raw_cells_and_stable_ids_under_reorder(self):
        mapping = {"entry_key":"ID","lemma":"Verbete","pt":"PT","en":"EN"}
        a = self.dir / "fontes.tsv"
        header = "ID\tVerbete\tPT\tEN\n"
        rows = ["abc\ta\u0303\t=teste\t\n","xyz\ta\u0303\tOutro sentido\t-\n"]
        a.write_text(header + "".join(rows), encoding="utf-8")
        first = app.import_sheet(a,mapping,"teste")
        a.write_text(header + "".join(reversed(rows)), encoding="utf-8")
        self.assertEqual(first, app.import_sheet(a,mapping,"teste"))
        self.assertEqual(len({row["id"] for row in first}),2)
        row = next(r for r in first if r["entryKey"]=="abc")
        self.assertEqual(row["rawCells"]["PT"], "=teste")
        self.assertEqual(row["rawCells"]["EN"], "")
        self.assertEqual(row["lemmaNfc"], "ã")
        self.assertEqual(row["lemmaRaw"], "a\u0303")

    def test_duplicate_sheet_keys_fail_without_deduplicating(self):
        a=self.dir/"fontes.tsv"
        a.write_text("ID\tF\tP\tI\nx\ta\ta\ta\nx\tb\tb\tb\n",encoding="utf-8")
        with self.assertRaisesRegex(app.Invalid,"chave vazia/repetida"):
            app.import_sheet(a,{"entry_key":"ID","lemma":"F","pt":"P","en":"I"},"teste")

    def test_conllu_preserves_metadata_as_unreviewed(self):
        a=self.dir/"fonte.conllu"
        a.write_text("# sent_id = 1\n# text = a\n# text_por = \n# text_eng = (Folha 1)\n1\ta\ta\tX\t_\t_\t0\troot\t_\t_\n",
                     encoding="utf-8")
        row=app.import_conllu(a,"teste","a"*40)[0]
        self.assertEqual(row["metadataRaw"]["text_eng"],"(Folha 1)")
        self.assertEqual(row["metadataRaw"]["text_por"],"")
        self.assertEqual(row["firstLine"],1)
        self.assertEqual(row["status"],"candidato")
        with self.assertRaisesRegex(app.Invalid,"Blob"):
            app.import_conllu(a,"teste","a"*40,"0"*40)

    def test_corpus_audit_counts_unique_records_without_exporting_text(self):
        rows = [
            {"metadataRaw":{"text_por":["","glosa privada de amostra"],"text_eng":"(Folha 1)"}},
            {"metadataRaw":{"text_eng":"   "}},
        ]
        result = app.corpus_overview(rows,"a"*40,"b"*64)
        self.assertEqual(result["records"],2)
        self.assertEqual(result["both_nonempty"],1)
        self.assertEqual(result["fields"]["text_por"]["multiple_values"],1)
        self.assertEqual(result["fields"]["text_eng"]["reference_like"],1)
        self.assertNotIn("glosa privada",app.canonical(result))

    def test_csv_blocks_formulas_without_changing_visible_values_elsewhere(self):
        for raw in ("=sum(1,2)","\tvalor"," +1","@função","-1"):
            self.assertEqual(app.safe_csv_cell(raw),"'"+raw)
        self.assertEqual(app.safe_csv_cell("ãβ’"),"ãβ’")


if __name__ == "__main__":
    unittest.main()
