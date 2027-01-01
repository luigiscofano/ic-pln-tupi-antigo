"""Fila de conferência que exibe localizadores, sem reproduzir verbetes."""

from html import escape
from pathlib import Path

ALERTAS = {
    "formula_or_error": "Tipo de célula",
    "missing_pt": "Sem glosa PT",
    "missing_en": "Sem glosa EN",
    "empty_lemma": "Sem lema",
    "replacement_character": "Caractere de substituição",
    "control_character": "Caractere de controle",
    "canonical_unicode_change": "Mudança NFC",
    "possible_homograph_or_duplicate": "Forma repetida",
}
GRUPOS = {
    "candidato_unico": "Único em NFC",
    "ambiguo": "Ambíguo em NFC",
    "espacos_no_hifen": "Espaços no hífen",
    "sem_coincidencia": "Sem coincidência",
}


def celula(valor) -> str:
    return f"<td>{escape(str(valor))}</td>"


def montar_linha(item: dict, flags: list, sugestao: dict) -> str:
    origem = item.get("row", item["id"])
    notas = " · ".join(ALERTAS[nome] for nome in flags)
    celulas = ", ".join(item.get("celulas_sensiveis", [])) or "—"
    estado = GRUPOS[sugestao["estado"]]
    locais = ", ".join(sugestao["locais"]) or "—"
    valores = (origem, notas, celulas, estado, locais)
    return "<tr>" + "".join(map(celula, valores)) + "</tr>"


def gerar_fila(registros: list, auditoria: dict, cotejo: dict, destino: Path):
    alertas = {a["id"]: a["flags"] for a in auditoria["alerts"]}
    indices = {c["id"]: c for c in cotejo["candidatos"]}
    prioridades = {nome: nivel for nivel, nome in enumerate(ALERTAS)}

    def prioridade(item):
        return min(prioridades[nome] for nome in alertas[item["id"]])

    pendentes = [r for r in registros if r["id"] in alertas]
    linhas = [
        montar_linha(item, alertas[item["id"]], indices[item["id"]])
        for item in sorted(pendentes, key=prioridade)
    ]
    opcoes = [
        f"<option>{nome}</option>"
        for codigo, nome in ALERTAS.items()
        if codigo in auditoria["por_alerta"]
    ]
    resumo = [
        f"<li>{nome} · {cotejo['contagem'].get(chave, 0)}</li>"
        for chave, nome in GRUPOS.items()
    ]
    modelo = Path(__file__).with_name("fila.html").read_text(encoding="utf-8")
    conteudo = modelo.format(
        total=len(registros),
        pendentes=len(linhas),
        base=auditoria["sha256"],
        pdf=cotejo["fonte_pdf"],
        opcoes="\n".join(opcoes),
        resumo="\n".join(resumo),
        linhas="\n".join(linhas),
    )
    destino.write_text(conteudo, encoding="utf-8")
