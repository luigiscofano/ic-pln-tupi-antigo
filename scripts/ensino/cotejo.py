"""Audita, em memória, uma rodada de reincorporação de candidatos com IDs originais."""
import argparse
import csv
import json
from pathlib import Path
import sys

from . import chaves, preparar
from .chaves import CHAVE, exigir

MAPA = preparar.DATA / "fontes/carvalho-navarro-mapa.json"


def tabela(arquivo):
    dados = arquivo.read_bytes()
    linhas, vazias = chaves.ler_tabela(dados, ".tsv", None)
    exigir(not vazias and all(l.chave for l in linhas), "TSV sem chave ou com linha vazia.")
    return {l.chave: l for l in linhas}, chaves.sha(dados)


def versao(pasta):
    arquivo = pasta / "registro.json"
    edicao, itens, selo = chaves.carregar_registro(arquivo)
    registro = chaves.ler_json(arquivo)
    linhas, digest = tabela(pasta / "candidatos.tsv")
    exigir(registro["sha256"] == selo and registro["tsv_sha256"] == digest
           and registro["mapa"] == chaves.MAPA, "Registro e TSV incompatíveis.")
    exigir({k for k, v in itens.items() if v["ativo"]} == linhas.keys(),
           "IDs ativos divergentes.")
    for chave, linha in linhas.items():
        exigir(itens[chave]["assinatura"] == linha.assinatura
               and itens[chave]["forma"] == linha.forma, "Assinatura incompatível.")
    return linhas, edicao, registro


def indice(arquivo, chave, obrigatorias):
    with arquivo.open(encoding="utf-8-sig", newline="") as f:
        leitor = csv.DictReader(f, delimiter="\t", strict=True)
        nomes = leitor.fieldnames or []
        exigir(len(nomes) == len(set(nomes)) and {chave, *obrigatorias} <= set(nomes),
               "Cabeçalho de revisão inválido.")
        resultado = {}
        for linha in leitor:
            exigir(None not in linha and None not in linha.values(), "Linha irregular.")
            k = linha[chave]
            exigir(chaves.id_valido(k) and k not in resultado, "ID ausente ou repetido.")
            resultado[k] = linha
        return resultado


def auditar(original, anterior, atual, analise, adicoes, pendentes):
    fonte, _, _ = versao(original)
    antes, edicao, pai = versao(anterior)
    depois, nova_edicao, filho = versao(atual)
    exigir(edicao == nova_edicao and filho["registro_anterior"] == pai["sha256"],
           "A versão atual não descende da anterior.")
    inclusoes, _ = tabela(adicoes)
    casos = indice(analise, "id", ("linha", "pdf", "estado", "lema", "glosa_fonte", "pergunta"))
    fila = indice(pendentes, CHAVE, ("linha", "pagina_pdf", "glosa_fonte", "decisao_em_aberto"))
    exigir(not (antes.keys() & casos.keys()) and not (inclusoes.keys() & fila.keys())
           and casos.keys() == inclusoes.keys() | fila.keys(), "Divisão dos casos inconsistente.")
    exigir(depois.keys() == antes.keys() | inclusoes.keys(), "Conjunto final de IDs incorreto.")
    for grupo in (antes, inclusoes):
        exigir(all(depois[k].valores == l.valores for k, l in grupo.items()),
               "Conteúdo alterado durante a incorporação.")

    # A linha só confirma a localização no instantâneo original. A identidade é o ID.
    # Uma célula multilinha ocupa várias linhas físicas no TSV, mas só uma na planilha.
    posicoes = {k: str(n) for n, k in enumerate(fonte, start=2)}
    for k, caso in casos.items():
        exigir(caso["linha"] == posicoes.get(k)
               and caso["pdf"].isascii() and caso["pdf"].isdigit() and int(caso["pdf"]) > 0,
               "Origem documental inconsistente.")
        if k in fila:
            exigir(caso["estado"] == "revisão humana" and caso["pergunta"].strip()
                   and fila[k]["linha"] == caso["linha"] and fila[k]["pagina_pdf"] == caso["pdf"]
                   and fila[k]["glosa_fonte"] == caso["glosa_fonte"]
                   and fila[k]["decisao_em_aberto"] == caso["pergunta"], "Pendência incoerente.")
        else:
            lema, _, glosa, _, _ = inclusoes[k].valores
            exigir(caso["estado"] == "candidato" and not caso["pergunta"].strip()
                   and lema.strip() and lema == caso["lema"] and glosa == caso["glosa_fonte"],
                   "Candidato divergente da leitura documentada.")

    mapa = chaves.ler_json(MAPA)
    exigir(mapa == chaves.MAPA, "Mapa incompatível.")
    lote = preparar.import_sheet(atual / "candidatos.tsv", mapa, chaves.FONTE)
    exigir(len(lote) == len(depois) == len({r["id"] for r in lote})
           and {r["entryKey"] for r in lote} == depois.keys(), "Perda ou colisão na importação.")
    for r in lote:
        k = r["entryKey"]
        bruto = dict(zip(chaves.CABECALHO, (*depois[k].valores, k), strict=True))
        exigir(r["status"] == "candidato" and r["rawCells"] == bruto
               and r["id"] == chaves.FONTE + "-" + chaves.resumo(k)[:20],
               "A importação alterou campos, identidade ou estado.")
    return {"analisados": len(casos), "anteriores_intactos": len(antes),
            "reincorporados": len(inclusoes), "pendentes": len(fila),
            "candidatos": len(lote), "celulas_conferidas": len(lote) * len(chaves.CABECALHO)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for nome in ("original", "anterior", "atual"):
        parser.add_argument("--" + nome, type=Path, required=True, help="Pasta com TSV e registro")
    for nome in ("analise", "adicoes", "pendentes"):
        parser.add_argument("--" + nome, type=Path, required=True, help="Arquivo TSV da rodada")
    args = parser.parse_args(argv)
    try:
        totais = auditar(**vars(args))
    except (OSError, csv.Error, ValueError, KeyError, TypeError, RecursionError):
        # Nem mesmo em caso de erro imprimir caminhos, células ou identificadores privados.
        print("Cotejo inválido. Confira versões, IDs, partição e campos no ambiente privado.",
              file=sys.stderr)
        return 1
    print(json.dumps(totais, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
