"""Identidade local da tabela Carvalho–Navarro. Não avalia nem publica conteúdo."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
import unicodedata
import uuid
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

FONTE = "carvalho-navarro"
MAPA = dict(entry_key="ID_FONTE_ESTAVEL", lemma="TUPI O.O.",
            alternate_spelling="TUPI O.N.", pt="PTBR", en="ENUS",
            explanation="EXPLICAÇÃO PTBR")
CHAVE = MAPA["entry_key"]
CAMPOS = tuple(v for v in MAPA.values() if v != CHAVE)
CABECALHO = (*CAMPOS, CHAVE)
VERSAO = 1


def exigir(condicao, mensagem):
    if not condicao:
        raise ValueError(mensagem)


def sha(dados):
    return hashlib.sha256(dados).hexdigest()


def resumo(obj):
    return sha(json.dumps(obj, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False).encode("utf-8"))


def sem_repeticao(pares):
    obj = {}
    for nome, valor in pares:
        exigir(nome not in obj, "Campo JSON duplicado.")
        obj[nome] = valor
    return obj


def ler_json(caminho):
    obj = json.loads(caminho.read_text(encoding="utf-8-sig"), object_pairs_hook=sem_repeticao)
    exigir(isinstance(obj, dict), "Esperava um objeto JSON.")
    return obj


def texto_valido(s):
    return (isinstance(s, str) and bool(s.strip()) and s == s.strip()
            and not any(unicodedata.category(c) in {"Cc", "Cs"} for c in s))


def id_valido(s):
    return texto_valido(s) and not any(unicodedata.category(c) == "Cf" for c in s)


@dataclass(frozen=True)
class Linha:
    numero: int
    valores: tuple[str, ...]
    chave: str
    sensiveis: tuple[str, ...]

    @property
    def assinatura(self):
        # Só compara versões. Uma mudança de glosa não redefine a identidade.
        return resumo(self.valores)

    @property
    def forma(self):
        return resumo(unicodedata.normalize("NFC", self.valores[0]))


def linhas_xlsx(dados, aba, *, indice=False):
    try:
        import openpyxl
    except ImportError as exc:
        raise ValueError("Para XLSX, instale openpyxl conforme requirements.txt.") from exc
    livro = openpyxl.load_workbook(io.BytesIO(dados), read_only=True,
                                   data_only=False, keep_links=False)
    try:
        exigir(aba in livro.sheetnames, "Aba ausente. Confira --aba.")
        folha = livro[aba]
        # A dimensão declarada pode ser maior ou menor que os registros reais.
        folha.reset_dimensions()
        for numero, linha in enumerate(folha.iter_rows(), 1):
            valores, sensiveis = [], []
            for i, celula in enumerate(linha):
                v = celula.value
                if indice and i == 0 and type(v) is int:
                    v = str(v)
                exigir(v is None or isinstance(v, str),
                       f"Linha {numero}, coluna {i+1}: célula não textual. Confira a cópia.")
                if celula.data_type in ("f", "e"):
                    sensiveis.append(i)
                valores.append("" if v is None else v)
            yield numero, valores, sensiveis
    finally:
        livro.close()


def linhas_tsv(dados):
    leitor = csv.reader(io.StringIO(dados.decode("utf-8-sig"), newline=""),
                        delimiter="\t", strict=True)
    while True:
        inicio = leitor.line_num + 1
        linha = next(leitor, None)
        if linha is None:
            return
        yield inicio, linha, []


def ler_tabela(dados, tipo, aba):
    exigir(tipo in (".tsv", ".xlsx"), "Use .tsv ou .xlsx.")
    xlsx = tipo == ".xlsx"
    linhas = linhas_xlsx(dados, aba) if xlsx else linhas_tsv(dados)
    saida, vazias, vistos = [], [], set()
    try:
        _, nomes, sinais = next(linhas, (0, [], []))
        exigir(not sinais and len(set(nomes)) == len(nomes)
               and set(nomes) in (set(CAMPOS), set(CABECALHO)),
               "Cabeçalho inválido. Use os cinco nomes exatos e, opcionalmente, ID_FONTE_ESTAVEL.")
        for n, linha, sinais in linhas:
            if xlsx:  # Células vazias finais podem estar ausentes no XML.
                while len(linha) > len(nomes) and linha[-1] == "":
                    linha.pop()
                linha.extend([""] * (len(nomes) - len(linha)))
            if not linha:
                vazias.append(n)
                continue
            exigir(len(linha) == len(nomes), f"Linha {n}: quantidade incorreta de colunas.")
            if not any(linha):
                vazias.append(n)
                continue
            exigir(all("\x00" not in v and len(v) <= 131072 for v in linha),
                   f"Linha {n}: NUL ou campo acima do limite do leitor TSV.")
            celulas = dict(zip(nomes, linha))
            chave = celulas.get(CHAVE, "")
            criticas = tuple(nomes[i] for i in sinais)
            exigir(CHAVE not in criticas, f"Linha {n}: fórmula ou erro no identificador.")
            if chave:
                exigir(id_valido(chave), f"Linha {n}: ID inválido. Confira espaços e controles.")
                exigir(chave not in vistos, f"Linha {n}: ID repetido. Nenhuma fusão foi feita.")
                vistos.add(chave)
            valores = tuple(celulas[c] for c in CAMPOS)
            exigir(any(v.strip() for v in valores), f"Linha {n}: sem conteúdo textual.")
            saida.append(Linha(n, valores, chave, criticas))
    finally:
        linhas.close()
    exigir(saida, "Nenhuma linha com dados.")
    return saida, vazias


def conferir_espelho(caminho, linhas):
    """Exige uma transcrição textual completa, inclusive dos sinais de igual."""
    dados = caminho.read_bytes()
    leitor = linhas_xlsx(dados, "Originais", indice=True)
    try:
        _, cab, sinais = next(leitor, (None, [], []))
        exigir(not sinais and cab == ["Inicial", *CAMPOS], "Cabeçalho do espelho incompatível.")
        for l in linhas:
            _, row, sinais = next(leitor, (None, [], []))
            exigir(not l.chave and not sinais and row and row[0] == str(l.numero)
                   and len(row) <= 6 and row[1:] + [""] * (6 - len(row)) == list(l.valores),
                   f"Linha {l.numero}: divergência no espelho ou chave já presente.")
        exigir(next(leitor, None) is None, "O espelho tem linhas excedentes.")
    finally:
        leitor.close()
    return sha(dados)


def carregar_registro(caminho):
    doc = ler_json(caminho)
    selo = doc.pop("sha256", None)
    exigir(selo == resumo(doc), "Registro alterado ou incompleto. Restaure a cópia íntegra.")
    exigir(doc.get("versao") == VERSAO and doc.get("fonte") == FONTE
           and texto_valido(doc.get("edicao")) and isinstance(doc.get("itens"), dict)
           and doc["itens"], "Formato, edição ou fonte do registro incompatível.")
    for chave, item in doc["itens"].items():
        exigir(id_valido(chave) and isinstance(item, dict)
               and type(item.get("ativo")) is bool
               and all(isinstance(item.get(k), str) and re.fullmatch("[0-9a-f]{64}", item[k])
                       for k in ("assinatura", "forma")), "Item inválido no registro.")
    return doc["edicao"], doc["itens"], selo


def analisar(linhas, anteriores, inicial):
    por_texto, por_forma = defaultdict(list), defaultdict(list)
    for chave, item in anteriores.items():
        por_texto[item["assinatura"]].append(chave)
        por_forma[item["forma"]].append(chave)
    textos = Counter(l.assinatura for l in linhas)
    formas = Counter(l.forma for l in linhas)
    reservadas = {l.chave for l in linhas if l.chave}
    cache = {}
    for l in linhas:
        iguais = por_texto.get(l.assinatura, [])
        avisos, bloqueios = [], []
        if formas[l.forma] > 1 and l.valores[0].strip():
            avisos.append("forma_nfc_repetida")
        if textos[l.assinatura] > 1:
            avisos.append("cinco_campos_identicos")
        if not l.valores[0].strip():
            avisos.append("lema_ausente")
        if any(v.lstrip().startswith(("=", "+", "-", "@")) for v in (*l.valores, l.chave)):
            avisos.append("prefixo_de_formula")
        if l.sensiveis:
            bloqueios.append("formula_ou_erro_xlsx")

        chave = l.chave
        if chave:
            origem = "explicito"
            if not inicial:
                antigo = anteriores.get(chave)
                if not antigo:
                    bloqueios.append("id_desconhecido")
                elif not antigo["ativo"]:
                    bloqueios.append("id_inativo")
                elif antigo["assinatura"] != l.assinatura:
                    avisos.append("conteudo_alterado_com_id")
                    if iguais or antigo["forma"] != l.forma:
                        bloqueios.append("conferir_vinculo_explicito")
        elif textos[l.assinatura] > 1:
            origem = "pendente"
            bloqueios.append("duplicata_sem_id")
        elif inicial:
            origem = "novo"
        elif len(iguais) == 1 and anteriores[iguais[0]]["ativo"] and iguais[0] not in reservadas:
            chave, origem = iguais[0], "correspondencia_exata"
        else:
            origem = "pendente"
            bloqueios.append("correspondencia_ambigua_ou_reservada" if iguais
                             else "novo_ou_editado_sem_id")

        # Limite a lista por linha, inclusive quando milhares de formas coincidem.
        sugestoes, total = [], 0
        if bloqueios:
            grupo = l.forma if l.valores[0].strip() else l.assinatura
            if grupo not in cache:
                opcoes = por_forma.get(l.forma, []) if l.valores[0].strip() else iguais
                cache[grupo] = sorted(opcoes)
            opcoes = cache[grupo]
            total = len(opcoes)
            sugestoes = list(dict.fromkeys(iguais[:20] + opcoes[:20]))[:20]
        yield {"linha": l.numero, "id": chave, "origem": origem, "avisos": avisos,
               "bloqueios": bloqueios, "colunas_sensiveis": list(l.sensiveis),
               "sugestoes": sugestoes, "total_sugestoes": total}


def criar_modelo(lote, analise):
    return {"lote": lote, "decisoes": [
        {"linha": r["linha"], "acao": "manter" if r["id"] else "",
         "id": r["id"], "motivo": ""}
        for r in analise if r["bloqueios"]]}


def resolver(modelo, decisoes, analise, anteriores):
    exigir(decisoes.get("lote") == modelo["lote"], "Decisões de outro lote.")
    por_linha = {r["linha"]: r for r in analise if r["bloqueios"]}
    entradas = decisoes.get("decisoes")
    exigir(isinstance(entradas, list) and len(entradas) == len(por_linha),
           "É necessária uma decisão por pendência.")
    for d in entradas:
        exigir(isinstance(d, dict) and type(d.get("linha")) is int
               and d["linha"] in por_linha, "Decisão repetida ou linha inesperada.")
        r = por_linha.pop(d["linha"])
        chave, acao = d.get("id"), d.get("acao")
        erro = f"Linha {r['linha']}: decisão inválida ou sem justificativa."
        exigir(texto_valido(d.get("motivo")) and isinstance(chave, str), erro)
        if r["id"]:
            exigir(acao == "manter" and chave == r["id"], erro)
        elif acao == "novo":
            exigir(not chave or (id_valido(chave) and len(chave) <= 131072
                                 and chave not in anteriores), erro)
        else:
            exigir(acao == "vincular" and chave in anteriores, erro)
        r.update(id=chave, origem="manual_" + acao, motivo=d["motivo"])


def consolidar(linhas, analise, anteriores):
    itens = {k: dict(v, ativo=False) for k, v in anteriores.items()}
    usadas, candidatos = set(), set()
    arquivo = io.StringIO(newline="")
    escritor = csv.writer(arquivo, delimiter="\t", lineterminator="\r\n")
    escritor.writerow(CABECALHO)
    for l, r in zip(linhas, analise, strict=True):
        if not r["id"]:
            exigir(r["origem"] in ("novo", "manual_novo"), "Pendência sem resolução.")
            r["id"] = "cn-" + str(uuid.uuid4())
            exigir(r["id"] not in anteriores, "Colisão de UUID. Repita a operação.")
        chave = r["id"]
        exigir(chave not in usadas, f"Linha {l.numero}: ID atribuído duas vezes.")
        usadas.add(chave)
        # Mesmo cálculo de scripts/ensino/preparar.py, sem incluir o ID derivado no TSV.
        candidato = FONTE + "-" + resumo(chave)[:20]
        exigir(candidato not in candidatos, "Colisão de ID de candidato.")
        candidatos.add(candidato)
        itens[chave] = {"ativo": True, "assinatura": l.assinatura, "forma": l.forma}
        escritor.writerow((*l.valores, chave))
    return itens, arquivo.getvalue().encode("utf-8")


def salvar(pasta, arquivos):
    # Reserva exclusiva do diretório. O manifesto é sempre o último arquivo.
    pasta.mkdir(mode=0o700, parents=True, exist_ok=False)
    for nome, valor in arquivos.items():
        if not isinstance(valor, bytes):
            valor = (json.dumps(valor, ensure_ascii=False, indent=2, sort_keys=True)
                     + "\n").encode("utf-8")
        with (pasta / nome).open("xb") as f:
            f.write(valor)


def executar(args):
    inicial = args.comando == "iniciar"
    if args.mapa:
        exigir(ler_json(args.mapa) == MAPA, "O mapa diverge do contrato verificado.")
    if inicial:
        exigir(texto_valido(args.edicao), "Informe uma edição ou referência local.")
        edicao, anteriores, base = args.edicao, {}, None
    else:
        edicao, anteriores, base = carregar_registro(args.registro)
    dados = args.entrada.read_bytes()
    tipo = args.entrada.suffix.lower()
    linhas, vazias = ler_tabela(dados, tipo, args.aba)
    contexto = {"versao": VERSAO, "fonte": FONTE, "edicao": edicao,
                "entrada_sha256": sha(dados), "registro_anterior": base,
                "aba": args.aba if tipo == ".xlsx" else None, "formato": tipo,
                "mapa": MAPA}
    analise = list(analisar(linhas, anteriores, inicial))
    if inicial and args.espelho:
        exigir(tipo == ".xlsx", "O espelho só se aplica ao XLSX de origem.")
        contexto["espelho_sha256"] = conferir_espelho(args.espelho, linhas)
        for r in analise:
            if r["colunas_sensiveis"]:
                r["bloqueios"].remove("formula_ou_erro_xlsx")
                r["avisos"].append("literal_conferido_no_espelho")
    lote = resumo(contexto)
    modelo = criar_modelo(lote, analise)
    pendentes = len(modelo["decisoes"])
    relatorio = dict(contexto, lote=lote, linhas=analise, vazias_ignoradas=vazias,
                     registros=len(linhas), revisoes_solicitadas=pendentes,
                     avisos=dict(Counter(a for r in analise for a in r["avisos"])),
                     etapa="identificacao_de_candidatos")
    if args.decisoes:
        resolver(modelo, ler_json(args.decisoes), analise, anteriores)
    elif pendentes:
        relatorio["estado"] = "pendente"
        salvar(args.saida, {"pendencias.json": modelo, "relatorio.json": relatorio})
        print(f"{pendentes} pendência(s) em {len(linhas)} registros. Nenhum TSV emitido.")
        return 2

    itens, tsv = consolidar(linhas, analise, anteriores)
    registro = dict(contexto, itens=itens, tsv_sha256=sha(tsv))
    registro["sha256"] = resumo(registro)
    relatorio.update(estado="completo", tsv_sha256=sha(tsv),
                     registro_sha256=registro["sha256"],
                     ausentes_agora=sorted(k for k, v in anteriores.items()
                                           if v["ativo"] and not itens[k]["ativo"]),
                     inativos=sum(not v["ativo"] for v in itens.values()),
                     por_origem=dict(Counter(r["origem"] for r in analise)))
    salvar(args.saida, {"candidatos.tsv": tsv, "registro.json": registro,
                        "relatorio.json": relatorio})
    print(f"{len(linhas)} candidatos. {len(relatorio['ausentes_agora'])} ID(s) ausente(s) nesta versão.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="comando", required=True)
    for nome, descricao in [("iniciar", "Criar um registro para uma edição inédita."),
                            ("atualizar", "Conciliar com o último registro completo.")]:
        p = subs.add_parser(nome, help=descricao)
        p.add_argument("--entrada", type=Path, required=True, help="Cópia .xlsx ou .tsv")
        p.add_argument("--saida", type=Path, required=True, help="Nova pasta privada")
        p.add_argument("--aba", default="Dicionario", help="Apenas para XLSX")
        p.add_argument("--mapa", type=Path, help="Validar o mapa do repositório")
        p.add_argument("--decisoes", type=Path, help="Cópia preenchida de pendencias.json")
        if nome == "iniciar":
            p.add_argument("--espelho", type=Path, help="XLSX com aba Originais para cotejo literal")
            p.add_argument("--edicao", required=True, help="Identificação da fonte e edição")
        else:
            p.add_argument("--registro", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        return executar(args)
    except FileExistsError:
        print("Erro: destino existente. Escolha uma pasta nova.", file=sys.stderr)
    except (OSError, ValueError, csv.Error, BadZipFile, OverflowError, KeyError, ParseError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
