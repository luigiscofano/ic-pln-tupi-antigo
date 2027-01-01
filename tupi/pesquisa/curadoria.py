"""Liga uma seleção humana a registros da Fase 1, sem publicar o acervo."""

import json
from pathlib import Path

from .lexico import validar


def selecionar(arquivo: Path, escolhas: list) -> dict:
    """Cada decisão referencia uma linha e restringe a glosa ao texto atestado."""
    with arquivo.open(encoding="utf-8") as entrada:
        registros = [json.loads(linha) for linha in entrada]
    indice = {r["id"]: r for r in registros}
    if not escolhas or len(indice) != len(registros):
        raise ValueError("Seleção vazia ou registros duplicados.")
    sentidos = []
    for escolha in escolhas:
        registro = indice[escolha["registro"]]
        if registro.get("celulas_sensiveis"):
            raise ValueError("Confira as células sensíveis numa nova versão da base.")
        glosa = escolha["glosa"]
        if glosa not in registro["pt_raw"]:
            raise ValueError("Glosa ausente da célula original.")
        variantes = []
        if escolha.get("incluir_variante") is True:
            variantes.append(registro["alternate_raw"])
        sentidos.append({
            "id": escolha["id"],
            "registro": registro["id"],
            "fonte": registro["source_id"],
            "local": escolha["local"],
            "lema": registro["lemma_raw"],
            "variantes": variantes,
            "glosa": glosa,
            "classe": escolha["classe"],
            "revisao": escolha["revisao"],
            "status": escolha["status"],
            "variedade": escolha["variedade"],
            "uso_local": escolha["uso_local"],
        })
    validar(sentidos)
    return {"sentidos": sentidos}
