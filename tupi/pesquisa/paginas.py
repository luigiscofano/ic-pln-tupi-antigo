"""Leitura da camada textual do PDF. Não substitui a conferência da imagem."""

import re
import subprocess
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree

from .fontes import versao

# Lema em caixa alta seguido de ponto. As classes são pistas, nunca decisões.
INICIO = re.compile(r"^(.{1,48}?)\s*\.\s*(.*)$")
CLASSE = re.compile(
    r"^(substantivo|adjetivo|advérbio|partícula|prefixo|sufixo|"
    r"pronome|preposição|verbo(?: intransitivo| transitivo)?)\b",
    re.IGNORECASE,
)


def propor(texto: str) -> dict:
    partes = INICIO.match(texto)
    if not partes:
        return {}
    lema, resto = partes.groups()
    if not lema.isupper() or not any(c.isalpha() for c in lema):
        return {}
    classe = CLASSE.match(resto)
    return {
        "lema": lema,
        "classe": classe.group() if classe else None,
        "resto": resto,
    }


def extrair_linhas(pagina, corte: float | None) -> list[dict]:
    """Ordena por coluna, altura e posição horizontal, preservando a caixa."""
    if corte is not None and not 0 < corte < 1:
        raise ValueError("Corte de coluna fora do intervalo (0, 1).")
    limite = float(pagina.attrib["width"]) * corte if corte else None
    colunas = defaultdict(list)
    for linha in pagina.findall(".//{*}line"):
        palavras = linha.findall("{*}word")
        texto = " ".join(p.text or "" for p in palavras)
        caixa = [float(linha.attrib[k]) for k in ("xMin", "yMin", "xMax", "yMax")]
        esquerda, _, direita, _ = caixa
        coluna = 2 if limite and esquerda >= limite else 1
        cruza = limite is not None and esquerda < limite < direita
        colunas[coluna].append({
            "texto": texto,
            "caixa": caixa,
            "cruza_corte": cruza,
            "proposta": propor(texto),
        })

    resultado = []
    for coluna, linhas in sorted(colunas.items()):
        linhas.sort(key=lambda item: (item["caixa"][1], item["caixa"][0]))
        for numero, linha in enumerate(linhas, 1):
            resultado.append({
                **linha,
                "coluna": coluna,
                "linha": numero,
                "borda": numero <= 3 or numero > len(linhas) - 3,
            })
    return resultado


def ler_pdf(pdf: Path, inicio: int, fim: int, corte: float | None) -> dict:
    if inicio < 1 or fim < inicio:
        raise ValueError("Intervalo de páginas inválido.")
    comando = [
        "pdftotext", "-bbox-layout", "-enc", "UTF-8",
        "-f", str(inicio), "-l", str(fim), str(pdf.resolve()), "-",
    ]
    processo = subprocess.run(
        comando, capture_output=True, check=True, timeout=240
    )
    paginas = ElementTree.fromstring(processo.stdout).findall(".//{*}page")
    if len(paginas) != fim - inicio + 1:
        raise ValueError("O PDF não cobre todo o intervalo solicitado.")
    vazias = []
    linhas = []
    for numero, pagina in enumerate(paginas, inicio):
        itens = extrair_linhas(pagina, corte)
        if not itens:
            vazias.append(numero)
        for item in itens:
            local = f"{numero}:{item['coluna']}:{item['linha']}"
            linhas.append({**item, "pagina": numero, "local": local})
    return {
        "fonte": versao(pdf),
        "intervalo": [inicio, fim],
        "corte": corte,
        "sem_texto": vazias,
        "linhas": linhas,
    }
