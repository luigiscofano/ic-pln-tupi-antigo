"""Avaliação pareada de traduções com distribuição cega e chave separada."""

from collections import defaultdict
from random import Random


def identificar_pares(itens: list) -> set:
    pares = set()
    for item in itens:
        par = (item["id"], item["grupo"])
        if par in pares or par[1] not in {"A", "B"}:
            raise ValueError("Grupo inválido ou caso duplicado.")
        pares.add(par)
    casos = {codigo for codigo, _ in pares}
    if not casos or len(pares) != 2 * len(casos):
        raise ValueError("Cada caso precisa de A e B.")
    return pares


def cegar(tarefas: list, respostas: list, semente: int) -> tuple[list, list]:
    if identificar_pares(tarefas) != identificar_pares(respostas):
        raise ValueError("Respostas incompatíveis com as tarefas.")
    textos = {(t["id"], t["grupo"]): t for t in tarefas}
    ordem = list(respostas)
    Random(semente).shuffle(ordem)
    ficha = []
    chave = []
    for numero, resposta in enumerate(ordem, 1):
        codigo, grupo = resposta["id"], resposta["grupo"]
        tarefa = textos[codigo, grupo]
        traducao = resposta["traducao"]
        if not isinstance(traducao, str) or not traducao.strip():
            raise ValueError("Resposta vazia. Marque abstenções com [INCERTO].")
        ficha.append({
            "item": numero,
            "direcao": tarefa["direcao"],
            "frase": tarefa["frase"],
            "traducao": traducao,
            "nota": None,
            "observacao": "",
        })
        chave.append({"item": numero, "id": codigo, "grupo": grupo})
    return ficha, chave


def apurar(chave: list, ficha: list) -> dict:
    identificar_pares(chave)
    indice = {r["item"]: r for r in chave}
    if len(indice) != len(chave) or len(ficha) != len(chave):
        raise ValueError("Tamanho incompatível ou chave duplicada.")
    pares = defaultdict(dict)
    for linha in ficha:
        nota = linha["nota"]
        if type(nota) is not int or not 0 <= nota <= 4:
            raise ValueError("Preencha todas as notas com inteiros de 0 a 4.")
        caso = indice.pop(linha["item"], None)
        if caso is None:
            raise ValueError("Item repetido ou desconhecido.")
        pares[caso["id"]][caso["grupo"]] = nota >= 3
    taxas = {
        grupo: sum(p[grupo] for p in pares.values()) / len(pares)
        for grupo in ("A", "B")
    }
    return {
        "pares": len(pares),
        "aprovacao": taxas,
        "diferenca_pp": round(100 * (taxas["B"] - taxas["A"]), 6),
        "somente_a": sum(p["A"] and not p["B"] for p in pares.values()),
        "somente_b": sum(p["B"] and not p["A"] for p in pares.values()),
    }
