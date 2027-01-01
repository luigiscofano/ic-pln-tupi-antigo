"""Comandos de pesquisa reproduzíveis, sem chamadas de rede."""

import argparse
import json
import subprocess
from pathlib import Path

from tupi import exportar_jsonl

from .cotejo import comparar
from .curadoria import selecionar
from .experimento import apurar, cegar
from .fila import gerar_fila
from .fontes import gravar, importar, ler_json
from .lexico import DIRECOES, preparar
from .paginas import ler_pdf
from .painel import gerar_painel
from .revisao import anotacoes, avaliar, reconstruir


def auditar_base(args):
    registros, relatorio = importar(args.tabela, args.aba)
    exportar_jsonl(registros, args.saida / "registros.jsonl")
    gravar(args.saida / "auditoria.json", relatorio)
    if args.documento:
        cotejo = comparar(registros, ler_json(args.documento))
        gravar(args.saida / "cotejo.json", cotejo)
        gerar_fila(registros, relatorio, cotejo, args.saida / "fila.html")
    return {k: v for k, v in relatorio.items() if k != "alerts"}


def extrair(args):
    documento = ler_pdf(args.pdf, args.inicio, args.fim, args.corte)
    gravar(args.saida / "paginas.json", documento)
    gerar_painel(documento, args.saida / "revisar.html", args.completo)
    return {
        "linhas": len(documento["linhas"]),
        "sem_texto": documento["sem_texto"],
        "inicios_propostos": sum(bool(i["proposta"]) for i in documento["linhas"]),
    }


def revisar(args):
    documento = ler_json(args.documento)
    decisoes = anotacoes(documento, ler_json(args.revisao))
    grupos = reconstruir(documento, decisoes)
    resultado = avaliar(documento, decisoes)
    gravar(args.saida / "fragmentos.json", grupos)
    gravar(args.saida / "metricas.json", resultado)
    return resultado


def selecionar_sentidos(args):
    lexico = selecionar(args.registros, ler_json(args.escolhas))
    gravar(args.saida / "lexico.json", lexico)
    return {"acepcoes": len(lexico["sentidos"])}


def preparar_tarefas(args):
    lexico = ler_json(args.lexico)
    casos = ler_json(args.casos)
    tarefas = preparar(lexico, casos, args.direcao)
    gravar(args.saida / "tarefas.json", tarefas)
    gravar(args.saida / "lexico_usado.json", lexico)
    modelo = [
        {"id": t["id"], "grupo": t["grupo"], "traducao": ""}
        for t in tarefas
    ]
    gravar(args.saida / "respostas.json", modelo)
    return {"tarefas": len(tarefas), "traducoes_executadas": 0}


def distribuir(args):
    tarefas = ler_json(args.tarefas)
    respostas = ler_json(args.respostas)
    ficha, chave = cegar(tarefas, respostas, args.semente)
    gravar(args.saida / "ficha.json", ficha)
    gravar(args.saida / "chave.json", chave)
    return {"itens": len(ficha), "semente": args.semente}


def calcular(args):
    resultado = apurar(ler_json(args.chave), ler_json(args.ficha))
    gravar(args.saida / "resultado.json", resultado)
    return resultado


def argumentos():
    parser = argparse.ArgumentParser(description=__doc__)
    comandos = parser.add_subparsers(required=True)

    def comando(nome, funcao, *arquivos):
        sub = comandos.add_parser(nome)
        sub.set_defaults(executar=funcao)
        for arquivo in arquivos:
            sub.add_argument(arquivo, type=Path)
        sub.add_argument("--saida", type=Path, required=True, help="Nova pasta")
        return sub

    base = comando("base", auditar_base, "tabela")
    base.add_argument("--aba", default="Dicionario")
    base.add_argument("--documento", type=Path)
    pdf = comando("pdf", extrair, "pdf")
    pdf.add_argument("--inicio", type=int, required=True)
    pdf.add_argument("--fim", type=int, required=True)
    pdf.add_argument("--corte", type=float, help="Divisão horizontal, ex. 0.5")
    pdf.add_argument("--completo", action="store_true")
    comando("revisar", revisar, "documento", "revisao")
    comando("selecionar", selecionar_sentidos, "registros", "escolhas")
    lote = comando("preparar", preparar_tarefas, "lexico", "casos")
    lote.add_argument("--direcao", choices=DIRECOES, required=True)
    ficha = comando("cegar", distribuir, "tarefas", "respostas")
    ficha.add_argument("--semente", type=int, required=True)
    comando("apurar", calcular, "chave", "ficha")
    return parser, parser.parse_args()


def main():
    parser, args = argumentos()
    try:
        # Evita sobrescrever uma rodada ou uma revisão humana.
        args.saida.mkdir(parents=True, exist_ok=False)
        resultado = args.executar(args)
    except (
        ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError
    ) as erro:
        parser.error(str(erro))
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
