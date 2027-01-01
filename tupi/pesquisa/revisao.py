"""Decisões humanas explícitas e avaliação da segmentação nas linhas rotuladas."""

from collections import Counter
from unicodedata import combining, normalize

from tupi import distancia

ACOES = {"inicio", "continuar", "ignorar", "isolar"}


def identificacao(documento: dict) -> dict:
    return {k: documento[k] for k in ("fonte", "intervalo", "corte")}


def anotacoes(documento: dict, revisao: dict) -> dict:
    if identificacao(documento) != identificacao(revisao):
        raise ValueError("A fonte ou configuração diverge da revisão.")
    por_local = {item["local"]: item for item in documento["linhas"]}
    decisoes = {}
    for registro in revisao["decisoes"]:
        local = registro["local"]
        if local not in por_local or local in decisoes:
            raise ValueError(f"Local ausente ou repetido: {local}")
        if registro["texto"] != por_local[local]["texto"]:
            raise ValueError(f"O texto de origem mudou em {local}.")
        if registro["acao"] not in ACOES:
            raise ValueError(f"Ação desconhecida em {local}.")
        decisoes[local] = registro
    return decisoes


def reconstruir(documento: dict, decisoes: dict) -> list[dict]:
    """Liga somente linhas adjudicadas. Uma lacuna quebra a continuidade."""
    grupos = []
    atual = None
    for item in documento["linhas"]:
        local = item["local"]
        decisao = decisoes.get(local, {})
        acao = decisao.get("acao")
        if acao == "ignorar":
            continue
        if acao in (None, "isolar"):
            atual = None
            continue
        if acao == "inicio":
            atual = {
                "inicio": local,
                "fonte": documento["fonte"],
                "fragmentos": [],
                "status": "pending_review",
            }
            grupos.append(atual)
        elif atual is None or item["pagina"] > atual["fragmentos"][-1]["pagina"] + 1:
            raise ValueError(f"Continuação sem início contíguo em {local}.")
        atual["fragmentos"].append({
            **item,
            "transcricao": decisao.get("referencia") or None,
        })
    return grupos


def avaliar(documento: dict, decisoes: dict) -> dict:
    """Compara inícios por local e transcrições completas por linha em NFC."""
    contagens = Counter()
    for item in documento["linhas"]:
        decisao = decisoes.get(item["local"])
        if not decisao or decisao["acao"] == "isolar":
            continue
        inicio = decisao["acao"] == "inicio"
        proposto = bool(item["proposta"])
        contagens["rotuladas"] += 1
        if inicio and proposto:
            contagens["vp"] += 1
        elif inicio:
            contagens["fn"] += 1
        elif proposto:
            contagens["fp"] += 1

        referencia = normalize("NFC", decisao.get("referencia") or "")
        if referencia:
            leitura = normalize("NFC", item["texto"])
            contagens["edicoes"] += distancia(referencia, leitura)
            contagens["caracteres"] += len(referencia)
            if any(combining(c) for c in normalize("NFD", referencia)):
                contagens["com_marca"] += 1
                contagens["exatas"] += leitura == referencia

    dobro = 2 * contagens["vp"]
    total = dobro + contagens["fp"] + contagens["fn"]
    tamanho = contagens["caracteres"]
    marcadas = contagens["com_marca"]
    return {
        "linhas_no_documento": len(documento["linhas"]),
        "linhas_rotuladas": contagens["rotuladas"],
        "vp": contagens["vp"],
        "fp": contagens["fp"],
        "fn": contagens["fn"],
        "f1_inicios": dobro / total if total else None,
        "caracteres_referencia": tamanho,
        "cer_nfc": contagens["edicoes"] / tamanho if tamanho else None,
        "linhas_com_diacritico": marcadas,
        "exatidao_linhas_com_diacritico": (
            contagens["exatas"] / marcadas if marcadas else None
        ),
    }
