"""Entradas locais com identificação da versão e sem alteração da fonte."""

import hashlib
import json
from collections import Counter
from pathlib import Path
from unicodedata import normalize

from openpyxl import load_workbook

from tupi import auditar, importar_tsv

MAPA = (
    Path(__file__).resolve().parents[2]
    / "conteudo/ensino/fontes/carvalho-navarro-mapa.json"
)


def versao(caminho: Path) -> str:
    """O resumo identifica o arquivo exato, não um verbete permanente."""
    with caminho.open("rb") as arquivo:
        return hashlib.file_digest(arquivo, "sha256").hexdigest()


def ler_json(caminho: Path):
    return json.loads(caminho.read_text(encoding="utf-8-sig"))


def gravar(caminho: Path, dados) -> None:
    texto = json.dumps(dados, ensure_ascii=False, indent=2, allow_nan=False)
    caminho.write_text(texto + "\n", encoding="utf-8")


def ler_planilha(caminho: Path, aba: str) -> list[dict]:
    """Lê o mapa Carvalho–Navarro. Linhas do XLSX não são páginas da obra."""
    mapa = ler_json(MAPA)
    origem = versao(caminho)
    registros = []
    livro = load_workbook(caminho, read_only=True, data_only=False)
    try:
        if aba not in livro.sheetnames:
            raise ValueError(f"Aba não encontrada: {aba}")
        linhas = livro[aba].iter_rows()
        nomes = [celula.value for celula in next(linhas, ())]
        obrigatorios = set(mapa.values()) - {mapa["entry_key"]}
        if not obrigatorios.issubset(nomes) or len(set(nomes)) != len(nomes):
            raise ValueError("Verifique o cabeçalho e as colunas duplicadas.")

        for numero, linha in enumerate(linhas, 2):
            if all(c.value is None for c in linha):
                continue
            # O Excel pode interpretar uma glosa iniciada por "=" como fórmula.
            # Preservamos o literal sem calcular nem confiar no valor em cache.
            suspeitas = [
                c.coordinate for c in linha if c.data_type in {"f", "e"}
            ]
            campos = {
                nome: "" if c.value is None else str(c.value)
                for nome, c in zip(nomes, linha, strict=True)
            }
            lema = campos[mapa["lemma"]]
            registros.append({
                "id": f"{origem}:{aba}:{numero}",
                "source_id": origem,
                "sheet": aba,
                "celulas_sensiveis": suspeitas,
                "row": numero,
                "page": None,
                "line": None,
                "lemma_raw": lema,
                "lemma_nfc": normalize("NFC", lema),
                "alternate_raw": campos[mapa["alternate_spelling"]],
                "pt_raw": campos[mapa["pt"]],
                "en_raw": campos[mapa["en"]],
                "explanation_raw": campos[mapa["explanation"]],
                "status": "pending_review",
            })
    finally:
        livro.close()
    return registros


def importar(caminho: Path, aba: str) -> tuple[list, dict]:
    if caminho.suffix.lower() == ".tsv":
        registros = importar_tsv(caminho)
    elif caminho.suffix.lower() == ".xlsx":
        registros = ler_planilha(caminho, aba)
    else:
        raise ValueError("Use TSV da Fase 1 ou XLSX Carvalho–Navarro.")
    if not registros:
        raise ValueError("Nenhum registro encontrado.")
    relatorio = auditar(registros)
    flags = {item["id"]: item["flags"] for item in relatorio["alerts"]}
    for registro in registros:
        if registro.get("celulas_sensiveis"):
            flags.setdefault(registro["id"], []).append("formula_or_error")
    relatorio["alerts"] = [
        {"id": chave, "flags": valores} for chave, valores in flags.items()
    ]
    relatorio["flagged_records"] = len(flags)
    contagem = Counter(
        alerta for item in relatorio["alerts"] for alerta in item["flags"]
    )
    relatorio["por_alerta"] = dict(sorted(contagem.items()))
    relatorio["sha256"] = versao(caminho)
    return registros, relatorio
