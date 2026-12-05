"""Importa, audita e empacota material do laboratório de ensino."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata as ud
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "conteudo/ensino"
FIXTURE = DATA / "fixtures/oficina-pt.json"
SCHEMA = DATA / "schemas/acervo.v1.schema.json"
RUNTIME_SCHEMA = DATA / "schemas/pacote.v1.schema.json"
DEFAULT_OUTPUT = ROOT / "apps/ensino-web/public/conteudo.json"
SENSE_TABLES = ("lemmas", "senses", "examples", "occurrences")
CONTENT_TABLES = (*SENSE_TABLES, "exercises", "lessons")
NEXT_STATUS = {
    None: {"candidato"},
    "candidato": {"em_revisao"},
    "em_revisao": {"aprovado", "rejeitado", "candidato"},
    "aprovado": {"em_revisao"},
    "rejeitado": {"em_revisao"},
}
COMMIT = re.compile(r"^[0-9a-f]{40}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")


class Invalid(ValueError):
    """Entrada não satisfaz as invariantes do acervo."""


def decode_pairs(pairs):
    """JSON não pode sobrescrever silenciosamente uma chave auditável."""
    values = {}
    for key, value in pairs:
        if key in values:
            raise Invalid(f"Chave repetida no JSON: {key}")
        values[key] = value
    return values


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=decode_pairs)


def canonical(object_) -> str:
    return json.dumps(object_, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def write_json(path: Path, object_) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(object_, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))


def digest(object_) -> str:
    return hashlib.sha256(canonical(object_).encode("utf-8")).hexdigest()


def require(condition, message: str) -> None:
    if not condition:
        raise Invalid(message)


def check_schema(data, path=SCHEMA):
    validator = Draft202012Validator(read_json(path), format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(data), key=lambda issue: tuple(map(str, issue.path)))
    if errors:
        first = errors[0]
        field = ".".join(map(str, first.path)) or "(raiz)"
        raise Invalid(f"{field}: {first.message}")


def index(rows, label):
    result = {row["id"]: row for row in rows}
    require(len(result) == len(rows), f"IDs repetidos em {label}")
    return result


def reference(items, key, owner):
    require(key in items, f"{owner}: referência ausente {key}")
    return items[key]


def secure_url(url):
    if not url or any(character.isspace() or ord(character) < 32 for character in url):
        return False
    target = urlsplit(url)
    return target.scheme == "https" and bool(target.hostname) and not target.username and not target.password


def revision_history(acervo, indexes):
    histories = {}
    counts = Counter((r["table"], r["itemId"]) for r in acervo["reviews"])
    for review in acervo["reviews"]:
        table, item_id = review["table"], review["itemId"]
        item = reference(indexes[table], item_id, review["id"])
        history = histories.setdefault((table, item_id), [])
        expected_version = len(history) + 1
        require(review["version"] == expected_version, f"{review['id']}: versão esperada {expected_version}")
        previous = history[-1] if history else None
        require(review["status"] in NEXT_STATUS[previous["status"] if previous else None],
                f"{review['id']}: transição de revisão inválida")
        if previous:
            require(review["date"] >= previous["date"], f"{review['id']}: data anterior à revisão precedente")
        if review["version"] == counts[(table, item_id)] and review["status"] == "aprovado":
            require(review["contentDigest"] == digest(item), f"{item_id}: conteúdo alterado após aprovação")
        history.append(review)
    return histories


def validate(acervo):
    check_schema(acervo)
    indexes = {table: index(acervo[table], table) for table in ("sources", *CONTENT_TABLES, "reviews")}
    sources = indexes["sources"]
    for source in acervo["sources"]:
        if source.get("url"):
            require(secure_url(source["url"]), f"{source['id']}: URL HTTPS inválida")
        if source["rights"] == "distribuivel":
            require(bool(source.get("license") and source.get("attribution") and source.get("pin")),
                    f"{source['id']}: falta licença, atribuição ou versão fixada")
            require(bool(COMMIT.fullmatch(source["pin"]) or SHA256.fullmatch(source["pin"])),
                    f"{source['id']}: versão deve ser commit completo ou SHA-256")
            require(secure_url(source.get("url", "")), f"{source['id']}: fonte distribuível requer URL HTTPS")
    for term in acervo["lemmas"]:
        reference(sources, term["sourceId"], term["id"])
        require(ud.normalize("NFC", term["raw"]) == term["nfc"], f"{term['id']}: a cópia NFC não corresponde à forma original")
    for sense in acervo["senses"]:
        reference(indexes["lemmas"], sense["lemmaId"], sense["id"])
        reference(sources, sense["sourceId"], sense["id"])
    seen_locations = set()
    for example in acervo["examples"]:
        reference(sources, example["sourceId"], example["id"])
        external_key = (example["sourceId"], example["externalId"])
        require(external_key not in seen_locations, f"{example['id']}: ID externo repetido na fonte")
        seen_locations.add(external_key)
        if example.get("url"):
            require(secure_url(example["url"]), f"{example['id']}: URL HTTPS inválida")
    occurrences = set()
    for token in acervo["occurrences"]:
        reference(indexes["examples"], token["exampleId"], token["id"])
        key = (token["exampleId"], token["position"])
        require(key not in occurrences, f"{token['id']}: posição repetida no exemplo")
        occurrences.add(key)
        if token.get("senseId"):
            sense = reference(indexes["senses"], token["senseId"], token["id"])
            if token.get("lemmaId"):
                require(token["lemmaId"] == sense["lemmaId"], f"{token['id']}: sentido não pertence ao lema")
        if token.get("lemmaId"):
            reference(indexes["lemmas"], token["lemmaId"], token["id"])
    for exercise in acervo["exercises"]:
        eid = exercise["id"]
        item_ids = index(exercise["items"], eid)
        require(all(key in item_ids for key in exercise["answer"]), f"{eid}: resposta fora das opções")
        if exercise["type"] == "choice":
            texts = [ud.normalize("NFC", item["text"]) for item in item_ids.values()]
            require(len(set(texts)) == len(texts), f"{eid}: opções indistinguíveis")
            require(len(exercise["answer"]) == 1, f"{eid}: escolha requer uma resposta")
        else:
            require(set(exercise["answer"]) == item_ids.keys(), f"{eid}: ordenação requer todos os tokens")
        for source_id in exercise["sourceIds"]:
            reference(sources, source_id, eid)
        for example in exercise["exampleIds"]:
            reference(indexes["examples"], example, eid)
        for sense in exercise["senseIds"]:
            reference(indexes["senses"], sense, eid)
    for lesson in acervo["lessons"]:
        for exercise in lesson["exerciseIds"]:
            reference(indexes["exercises"], exercise, lesson["id"])
        for prerequisite in lesson["prerequisiteIds"]:
            reference(indexes["lessons"], prerequisite, lesson["id"])
    def prerequisite_walk(lesson, stack):
        require(lesson["id"] not in stack, f"{lesson['id']}: ciclo em pré-requisitos")
        for parent in lesson["prerequisiteIds"]:
            prerequisite_walk(indexes["lessons"][parent], stack | {lesson["id"]})
    for lesson in acervo["lessons"]:
        prerequisite_walk(lesson, set())
    return indexes, revision_history(acervo, indexes)


class PublicationGate:
    """Recalcula a elegibilidade; o estado nunca é aceito sem o histórico."""
    def __init__(self, acervo, indexes, history):
        self.acervo, self.indexes, self.history = acervo, indexes, history

    def source_blocker(self, key):
        source = self.indexes["sources"][key]
        return [] if source["rights"] == "distribuivel" else [f"direitos não resolvidos: {key}"]

    def reasons(self, table, row):
        history = self.history.get((table, row["id"]), [])
        reasons = [] if history and history[-1]["status"] == "aprovado" else [f"revisão pendente: {row['id']}"]
        if "sourceId" in row:
            reasons += self.source_blocker(row["sourceId"])
        if table == "occurrences":
            example = self.indexes["examples"][row["exampleId"]]
            reasons += self.reasons("examples", example)
            if row.get("senseId"):
                reasons += self.reasons("senses", self.indexes["senses"][row["senseId"]])
            if row.get("lemmaId"):
                reasons += self.reasons("lemmas", self.indexes["lemmas"][row["lemmaId"]])
        if table == "examples":
            for field in ("raw", "teaching", "reviewedTranslation", "locator", "url"):
                if not row.get(field, "").strip():
                    reasons.append(f"{row['id']}: falta {field}")
        if table == "exercises":
            if not (row["senseIds"] or row["exampleIds"]):
                reasons.append(f"{row['id']}: falta referência linguística")
            for key in row["sourceIds"]:
                reasons += self.source_blocker(key)
            for target, field in (("senses", "senseIds"), ("examples", "exampleIds")):
                for key in row[field]:
                    item = self.indexes[target][key]
                    dependencies = {item["sourceId"]}
                    if target == "senses":
                        dependencies.add(self.indexes["lemmas"][item["lemmaId"]]["sourceId"])
                    if dependencies.difference(row["sourceIds"]):
                        reasons.append(f"{row['id']}: fonte de {key} não declarada")
                    reasons += self.reasons(target, item)
        if table == "senses":
            lemma = self.indexes["lemmas"][row["lemmaId"]]
            reasons += self.reasons("lemmas", lemma)
        if table == "lessons":
            for key in row["exerciseIds"]:
                reasons += self.reasons("exercises", self.indexes["exercises"][key])
            for key in row["prerequisiteIds"]:
                reasons += self.reasons("lessons", self.indexes["lessons"][key])
        return sorted(set(reasons))


def to_runtime(acervo, mode):
    indexes, history = validate(acervo)
    require(mode in {"demo", "official"}, "Modo de pacote desconhecido")
    require(mode == acervo["purpose"], "O propósito do acervo não corresponde ao pacote solicitado")
    gate = PublicationGate(acervo, indexes, history)
    output = {"schemaVersion": 1, "mode": mode, "version": acervo["version"], "sources": [], "lessons": []}
    public_sources = set()
    citations = {}
    for lesson in acervo["lessons"]:
        if mode == "official":
            problems = gate.reasons("lessons", lesson)
            require(not problems, f"{lesson['id']}: " + "; ".join(problems))
        public_lesson = {key: lesson[key] for key in ("id", "title", "objective", "minutes")}
        if "intro" in lesson:
            public_lesson["intro"] = lesson["intro"]
        public_lesson["exercises"] = []
        for key in lesson["exerciseIds"]:
            row = indexes["exercises"][key]
            public_lesson["exercises"].append({
                name: row[name] for name in ("id", "type", "intent", "prompt", "items", "answer", "feedback", "sourceIds")
            })
            if "stimulus" in row:
                public_lesson["exercises"][-1]["stimulus"] = row["stimulus"]
            public_sources.update(row["sourceIds"])
            if mode == "official":
                for example_id in row["exampleIds"]:
                    example = indexes["examples"][example_id]
                    source = indexes["sources"][example["sourceId"]]
                    # O usuário pode saltar à folha precisa, sem expor a tabela privada.
                    citation_id = "cit-" + digest((source["id"], example_id))[:24]
                    require(citation_id not in indexes["sources"], f"ID reservado para citação: {citation_id}")
                    citations[citation_id] = {
                        "id": citation_id, "title": f"{source['title']} · {example['locator']}",
                        "url": example["url"], "note": f"Registro {example['externalId']} · {source['attribution']} · {source['license']}",
                    }
                    public_lesson["exercises"][-1]["sourceIds"] = [*public_lesson["exercises"][-1]["sourceIds"], citation_id]
        output["lessons"].append(public_lesson)
    for key in sorted(public_sources):
        source = indexes["sources"][key]
        attribution = " · ".join(source[field] for field in ("attribution", "license") if source.get(field))
        public_source = {"id": key, "title": source["title"], "note": source.get("note", "")}
        if attribution:
            public_source["note"] = " · ".join(filter(None, (public_source["note"], attribution)))
        if source.get("url"):
            public_source["url"] = source["url"]
        output["sources"].append(public_source)
    output["sources"].extend(citations[key] for key in sorted(citations))
    check_schema(output, RUNTIME_SCHEMA)
    return output


def audit(acervo):
    indexes, history = validate(acervo)
    gate = PublicationGate(acervo, indexes, history)
    inventory = []
    for table in CONTENT_TABLES:
        for row in acervo[table]:
            revisions = history.get((table, row["id"]), [])
            status = revisions[-1]["status"] if revisions else "sem_historico"
            blockers = gate.reasons(table, row)
            inventory.append({"table": table, "id": row["id"], "source": row.get("sourceId", ""),
                              "language": row.get("language", ""), "status": status,
                              "eligible": not any(reason.startswith("direitos") for reason in blockers),
                              "official_ready": not blockers, "reasons": blockers})
    total = len(inventory)
    conflicts = Counter()
    lexemes = Counter((term["language"], term["nfc"]) for term in acervo["lemmas"])
    for (lang, _), count in lexemes.items():
        if count > 1:
            conflicts[f"grupos de possíveis homógrafos ({lang})"] += 1
    by_source = {}
    for source in acervo["sources"]:
        by_source[source["id"]] = dict(Counter(row["table"] for row in inventory if row["source"] == source["id"]))
    coverage = []
    encountered = set()
    for lesson in acervo["lessons"]:
        senses = set()
        for exercise_id in lesson["exerciseIds"]:
            senses.update(indexes["exercises"][exercise_id]["senseIds"])
        lemmas = {indexes["senses"][sid]["lemmaId"] for sid in senses}
        new_lemmas = lemmas - encountered
        encountered.update(lemmas)
        coverage.append({"lesson": lesson["id"], "objective": lesson["objective"],
                         "lemmas": len(lemmas), "new_lemmas": len(new_lemmas),
                         "exercises": len(lesson["exerciseIds"])})
    totals = {table: len(acervo[table]) for table in ("sources", *CONTENT_TABLES, "reviews")}
    fields_by_examples = {}
    for key in ("raw", "teaching", "sourceTranslation", "reviewedTranslation", "locator"):
        denominator = totals["examples"]
        present = sum(bool(row.get(key, "").strip()) for row in acervo["examples"])
        fields_by_examples[key] = {"total": denominator, "nonempty": present, "empty": denominator - present}
    return {"schemaVersion": 1, "purpose": acervo["purpose"], "data_digest": digest(acervo), "version": acervo["version"],
            "totals": totals, "by_source": by_source,
            "by_language": dict(Counter(row["language"] for row in inventory if row["language"])),
            "status": dict(Counter(row["status"] for row in inventory)),
            "funil": {"importados": total, "elegiveis_por_direitos": sum(row["eligible"] for row in inventory),
                      "revisados": sum(row["status"] in {"aprovado", "rejeitado"} for row in inventory),
                      "aprovados": sum(row["status"] == "aprovado" for row in inventory),
                      "nos_exercicios_da_demo": len({eid for lesson in acervo["lessons"] for eid in lesson["exerciseIds"]}) if acervo["purpose"] == "demo" else 0,
                      "exercicios_em_licoes_oficiais_elegiveis": len({eid for lesson in acervo["lessons"] if not gate.reasons("lessons", lesson)
                                                                                    for eid in lesson["exerciseIds"]}) if acervo["purpose"] == "official" else 0},
            "potential_homographs": dict(conflicts), "coverage": coverage, "inventory": inventory,
            "example_field_counts": fields_by_examples}


def safe_csv_cell(value):
    # Afeta somente a planilha de inspeção, nunca o dado canônico.
    text = str(value)
    return "'" + text if text.startswith(("\t", "\r", "\n")) or text.lstrip().startswith(("=", "+", "-", "@")) else text


def write_reports(directory, report):
    write_json(directory / "auditoria.json", report)
    fields = ("table", "id", "source", "language", "status", "eligible", "official_ready", "reasons")
    with (directory / "inventario.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for item in report["inventory"]:
            values = dict(item, reasons="; ".join(item["reasons"]))
            writer.writerow({key: safe_csv_cell(value) for key, value in values.items()})
    process_version = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    lines = ["# Auditoria da Fase 2", "", f"Perfil: {report['purpose']}; versão dos dados: {report['version']}.",
             "", f"SHA-256 dos dados canônicos: `{report['data_digest']}`.",
             "", f"SHA-256 do processador: `{process_version}`.",
             "", "Comando: `python scripts/ensino/preparar.py audit --input ARQUIVO --out-dir PASTA`.",
             "", "## Inventário", "", "| Entidade | Contagem |", "| --- | ---: |"]
    lines += [f"| {name} | {count} |" for name, count in report["totals"].items()]
    lines += ["", "## Funil", ""]
    lines += [f"- {name}: {count}" for name, count in report["funil"].items()]
    lines += ["", "## Presença de campos nas frases", "", "| Campo | Preenchidos / total | Vazios |", "| --- | ---: | ---: |"]
    for key, counts in report["example_field_counts"].items():
        rate = f" ({100 * counts['nonempty'] / counts['total']:.1f}%)" if counts["total"] else ""
        lines.append(f"| {key} | {counts['nonempty']} / {counts['total']}{rate} | {counts['empty']} |")
    lines += ["", "## Cobertura didática", "", "| Lição | Lemas vinculados | Novos | Exercícios |", "| --- | ---: | ---: | ---: |"]
    for row in report["coverage"]:
        lines.append(f"| {row['lesson']} | {row['lemmas']} | {row['new_lemmas']} | {row['exercises']} |")
    lines += ["", "As quantidades contam entidades de tipos diferentes; não representam pessoas, acurácia de OCR ou qualidade de tradução.",
              "A versão de demonstração não contém material didático aprovado e não mede aprendizagem.", ""]
    (directory / "RELATORIO.md").write_bytes("\n".join(lines).encode("utf-8"))


def cell_map(header, mapping):
    required = {"entry_key", "lemma", "pt", "en"}
    require(required <= set(mapping) <= required | {"alternate_spelling", "explanation", "location"},
            "Mapa de colunas precisa de entry_key, lemma, pt e en; campos opcionais: alternate_spelling, explanation, location")
    require(len(header) == len(set(header)), "Cabeçalhos repetidos")
    require(len(set(mapping.values())) == len(mapping), "Cada campo deve usar uma coluna diferente")
    require(set(mapping.values()) <= set(header), "Uma coluna mapeada não consta do arquivo")
    return mapping


def check_key(key):
    require(bool(re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,79}", key)), "ID da fonte inválido")


def import_sheet(tsv_path, mapping, source_id):
    """Preserva a linha bruta; só a chave explícita autoriza gerar ID estável."""
    check_key(source_id)
    data = []
    seen = set()
    with tsv_path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file, delimiter="\t")
        cols = cell_map(reader.fieldnames or [], mapping)
        for row in reader:
            require(None not in row and all(value is not None for value in row.values()),
                    f"Linha {reader.line_num}: número de células inesperado")
            entry_key = row[cols["entry_key"]]
            require(bool(entry_key.strip()) and entry_key not in seen, f"Linha {reader.line_num}: chave vazia/repetida")
            seen.add(entry_key)
            item_id = f"{source_id}-{digest(entry_key)[:20]}"
            raw = row[cols["lemma"]]
            data.append({"id": item_id, "sourceId": source_id, "entryKey": entry_key, "rawCells": row,
                         "lemmaRaw": raw, "lemmaNfc": ud.normalize("NFC", raw), "status": "candidato",
                         "fields": {key: row[label] for key, label in cols.items()}})
    return sorted(data, key=lambda record: record["id"])


def import_conllu(path, source_id, pin, expected_blob=None):
    check_key(source_id)
    require(bool(COMMIT.fullmatch(pin)), "Informe commit Git completo com 40 dígitos hexadecimais")
    result = {}
    raw_bytes = path.read_bytes()
    if expected_blob is not None:
        # SHA-1 é usado aqui para comparar a identidade do blob Git publicado, não para assinatura.
        blob_hash = hashlib.sha1(f"blob {len(raw_bytes)}\0".encode("ascii") + raw_bytes, usedforsecurity=False).hexdigest()
        require(blob_hash == expected_blob, "Blob CoNLL-U não corresponde à origem declarada")
    lines = raw_bytes.decode("utf-8-sig").splitlines()
    block, start_line = [], 1
    for pos, line in enumerate([*lines, ""], 1):
        if line.strip():
            if not block:
                start_line = pos
            block.append(line)
            continue
        if not block:
            continue
        meta, comments, tokens = {}, [], []
        for raw in block:
            if raw.startswith("#"):
                comments.append(raw)
                key, sep, value = raw.removeprefix("# ").partition(" = ")
                if sep:
                    if key in meta:
                        require(key not in {"sent_id", "text"}, f"Linha {start_line}: comentário repetido {key}")
                        previous = meta[key]
                        meta[key] = [*previous, value] if isinstance(previous, list) else [previous, value]
                    else:
                        meta[key] = value
            else:
                cols = raw.split("\t")
                require(len(cols) == 10, f"Linha {start_line}: token CoNLL-U sem dez campos")
                tokens.append(cols)
        external_id = meta.get("sent_id", "")
        require(bool(external_id) and external_id not in result, f"Linha {start_line}: sent_id vazio/repetido")
        result[external_id] = {"id": f"{source_id}-{digest(external_id)[:20]}", "sourceId": source_id,
                               "pin": pin, "externalId": external_id, "firstLine": start_line,
                               "lastLine": pos - 1, "metadataRaw": meta, "commentsRaw": comments, "tokensRaw": tokens,
                               "raw": meta.get("text", ""), "status": "candidato"}
        block = []
    return [result[key] for key in sorted(result)]


def corpus_overview(records, pin, input_sha):
    """Conta presença e sinais de revisão, não qualidade de tradução."""
    report = {"schemaVersion": 1, "pin": pin, "inputSha256": input_sha, "records": len(records),
              "linguisticValidation": False, "fields": {}, "both_nonempty": 0}
    field_names = ("text_por", "text_eng")

    def values(metadata, field):
        raw = metadata.get(field, [])
        return [raw] if isinstance(raw, str) else raw

    for field in field_names:
        inspected = [values(row["metadataRaw"], field) for row in records]
        # Referências editoriais entre parênteses são apenas um indício de triagem.
        nonempty = sum(any(value.strip() for value in row) for row in inspected)
        report["fields"][field] = {
            "nonempty": nonempty,
            "empty_or_absent": len(records) - nonempty,
            "multiple_values": sum(len(row) > 1 for row in inspected),
            "reference_like": sum(any(re.fullmatch(r"\([^()]+\)", value.strip()) for value in row) for row in inspected),
        }
    report["both_nonempty"] = sum(
        all(any(value.strip() for value in values(row["metadataRaw"], field)) for field in field_names)
        for row in records
    )
    return report


def write_corpus_overview(directory, report):
    write_json(directory / "tudet-agregado.json", report)
    columns = ("nonempty", "empty_or_absent", "multiple_values", "reference_like")
    with (directory / "tudet-agregado.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("field", "records", *columns))
        for field, counts in report["fields"].items():
            writer.writerow((field, report["records"], *(counts[col] for col in columns)))
    lines = ["# Inventário agregado de TuDeT", "",
             f"- Commit: `{report['pin']}`.",
             f"- SHA-256 da entrada: `{report['inputSha256']}`.",
             f"- Total de IDs de sentença distintos: {report['records']}.",
             f"- Registros com os dois campos preenchidos: {report['both_nonempty']}.",
             "", "| Campo | Preenchido | Ausente ou vazio | Repetido | Possível referência |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for field, counts in report["fields"].items():
        lines.append(f"| `{field}` | {counts['nonempty']} | {counts['empty_or_absent']} | "
                     f"{counts['multiple_values']} | {counts['reference_like']} |")
    lines += ["", "Cada coluna conta registros, não glosas validadas. Um campo pode aparecer mais de uma vez.",
              "Possível referência indica valor inteiro entre parênteses; é um sinal de triagem, não classificação revisada.",
              "Nenhuma frase foi aprovada, e nenhum texto individual foi exportado neste inventário.", ""]
    (directory / "TUDET-AGREGADO.md").write_bytes("\n".join(lines).encode("utf-8"))


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    for action in ("validate", "build", "audit"):
        cmd = sub.add_parser(action)
        cmd.add_argument("--input", type=Path, default=FIXTURE)
        if action == "build":
            cmd.add_argument("--mode", choices=("demo", "official"), default="demo")
            cmd.add_argument("--output", type=Path)
        if action == "audit":
            cmd.add_argument("--out-dir", type=Path, default=ROOT / "build/ensino")
    sheet = sub.add_parser("import-tsv")
    sheet.add_argument("--input", type=Path, required=True)
    sheet.add_argument("--column-map", type=Path, required=True)
    sheet.add_argument("--source-id", required=True)
    sheet.add_argument("--output", type=Path, required=True)
    for action in ("import-conllu", "audit-conllu"):
        conllu = sub.add_parser(action)
        conllu.add_argument("--input", type=Path, required=True)
        conllu.add_argument("--source-id", required=True)
        conllu.add_argument("--pin", required=True)
        conllu.add_argument("--expect-blob", required=(action == "audit-conllu"),
                            help="SHA-1 do blob Git para confirmar a origem dos bytes")
        if action == "import-conllu":
            conllu.add_argument("--output", type=Path, required=True)
        else:
            conllu.add_argument("--out-dir", type=Path, default=ROOT / "build/ensino")
    return cli


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.action == "import-tsv":
            records = import_sheet(args.input, read_json(args.column_map), args.source_id)
            write_json(args.output, {"inputSha256": hashlib.sha256(args.input.read_bytes()).hexdigest(), "candidates": records})
            print(f"{len(records)} candidatos. Nenhum foi publicado.")
            return 0
        if args.action in {"import-conllu", "audit-conllu"}:
            records = import_conllu(args.input, args.source_id, args.pin, args.expect_blob)
            source_sha = hashlib.sha256(args.input.read_bytes()).hexdigest()
            if args.action == "import-conllu":
                write_json(args.output, {"inputSha256": source_sha, "pin": args.pin, "candidates": records})
                print(f"{len(records)} candidatos. Campos brutos não são traduções aprovadas.")
            else:
                write_corpus_overview(args.out_dir, corpus_overview(records, args.pin, source_sha))
                print(f"{len(records)} registros, somente em contagens agregadas: {args.out_dir}")
            return 0
        acervo = read_json(args.input)
        if args.action == "validate":
            validate(acervo)
            print(f"Acervo válido: {acervo['purpose']} {acervo['version']}.")
        elif args.action == "build":
            require(args.mode == "demo" or args.output is not None, "Pacote oficial requer caminho --output explícito")
            output = args.output or DEFAULT_OUTPUT
            write_json(output, to_runtime(acervo, args.mode))
            print(f"Pacote {args.mode}: {output}")
        else:
            write_reports(args.out_dir, audit(acervo))
            print(f"Relatório: {args.out_dir}")
    except (OSError, ValueError, KeyError, csv.Error) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
