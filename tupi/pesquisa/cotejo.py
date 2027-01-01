"""Confronta lemas com inícios candidatos sem atribuir páginas."""

import re
from collections import Counter, defaultdict
from unicodedata import normalize


def chave_hifen(lema: str) -> str:
    """Tolera apenas espaços adjacentes ao hífen para sugerir conferência."""
    return re.sub(r"\s*-\s*", "-", lema)


def comparar(registros: list, documento: dict) -> dict:
    exato = defaultdict(list)
    alternativo = defaultdict(list)
    for item in documento["linhas"]:
        if item["proposta"]:
            lema = normalize("NFC", item["proposta"]["lema"])
            exato[lema].append(item["local"])
            alternativo[chave_hifen(lema)].append(item["local"])

    frequencias = Counter(r["lemma_nfc"] for r in registros)
    resultados = []
    for registro in registros:
        lema = registro["lemma_nfc"]
        locais = exato.get(lema, [])
        if not locais:
            locais = alternativo.get(chave_hifen(lema), [])
            estado = "espacos_no_hifen" if locais else "sem_coincidencia"
        elif len(locais) == 1 and frequencias[lema] == 1:
            estado = "candidato_unico"
        else:
            estado = "ambiguo"
        resultados.append({
            "id": registro["id"],
            "locais": locais,
            "estado": estado,
            "pagina_confirmada": False,
        })
    return {
        "fonte_pdf": documento["fonte"],
        "contagem": dict(Counter(r["estado"] for r in resultados)),
        "candidatos": resultados,
    }
