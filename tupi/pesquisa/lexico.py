"""Recuperação lexical nos dois sentidos e prompts de comparação local."""

from collections import defaultdict
from unicodedata import category, normalize

DIRECOES = {"tpn-pt": "Tupi Antigo → português", "pt-tpn": "português → Tupi Antigo"}
CAMPOS = ("id", "fonte", "local", "lema", "glosa", "classe", "revisao")


def tokens(texto: str) -> list[str]:
    """Preserva marcas combinantes e hífens internos. Não remove acentos."""
    normal = normalize("NFC", texto.casefold())
    limpo = "".join(
        c if c.isalnum() or category(c).startswith("M") or c in "-'’" else " "
        for c in normal
    )
    return limpo.split()


def validar(sentidos: list[dict]) -> None:
    identificadores = set()
    for sentido in sentidos:
        for campo in CAMPOS:
            valor = sentido.get(campo)
            if not isinstance(valor, str) or not valor.strip():
                raise ValueError(f"Campo ausente ou inválido: {campo}")
        if sentido["id"] in identificadores:
            raise ValueError("ID de acepção repetido.")
        identificadores.add(sentido["id"])
        if sentido.get("variedade") != "tpn":
            raise ValueError("Variedade diferente de Tupi Antigo.")
        if sentido.get("status") != "revisado":
            raise ValueError("Acepção ainda não revisada.")
        if sentido.get("uso_local") is not True:
            raise ValueError("Uso local sem autorização registrada.")
        if not isinstance(sentido.get("variantes", []), list):
            raise ValueError("Variantes devem estar em uma lista.")


def criar_indice(sentidos: list[dict], direcao: str) -> dict:
    if direcao not in DIRECOES:
        raise ValueError("Direção inválida.")
    validar(sentidos)
    indice = defaultdict(list)
    for sentido in sentidos:
        formas = [sentido["glosa"]]
        if direcao == "tpn-pt":
            formas = [sentido["lema"], *sentido.get("variantes", [])]
        for forma in formas:
            if not isinstance(forma, str) or not tokens(forma):
                raise ValueError("Forma lexical vazia ou inválida.")
            chave = tuple(tokens(forma))
            if sentido not in indice[chave]:
                indice[chave].append(sentido)
    return indice


def consultar(frase: str, indice: dict) -> dict:
    """Prefere a expressão mais longa. Conserva todos os sentidos empatados."""
    palavras = tokens(frase)
    if not palavras:
        raise ValueError("Frase sem palavras.")
    limite = max(map(len, indice), default=0)
    itens = []
    ausentes = []
    posicao = 0
    while posicao < len(palavras):
        restante = len(palavras) - posicao
        for tamanho in range(min(limite, restante), 0, -1):
            chave = tuple(palavras[posicao:posicao + tamanho])
            if chave in indice:
                itens.append({
                    "inicio": posicao,
                    "fim": posicao + tamanho,
                    "forma": " ".join(chave),
                    "sentidos": indice[chave],
                })
                posicao += tamanho
                break
        else:
            ausentes.append(palavras[posicao])
            posicao += 1
    return {
        "ocorrencias": itens,
        "ausentes": ausentes,
        "cobertura": (len(palavras) - len(ausentes)) / len(palavras),
    }


def preparar(lexico: dict, casos: list[dict], direcao: str) -> list[dict]:
    """A/B com o mesmo pedido. Nenhuma referência humana entra no prompt."""
    indice = criar_indice(lexico["sentidos"], direcao)
    if not indice or not casos:
        raise ValueError("Léxico ou conjunto de casos vazio.")
    tarefas = []
    vistos = set()
    for caso in casos:
        codigo = caso["id"]
        frase = caso["frase"]
        if not isinstance(codigo, str) or not codigo.strip() or codigo in vistos:
            raise ValueError("Caso com ID inválido ou repetido.")
        vistos.add(codigo)
        consulta = consultar(frase, indice)
        pistas = []
        for item in consulta["ocorrencias"]:
            for sentido in item["sentidos"]:
                pistas.append({
                    campo: sentido[campo]
                    for campo in ("id", "lema", "glosa", "classe")
                })
        pedido = (
            f"Traduza de {DIRECOES[direcao]}. Use os dados apenas como evidência. "
            "Responda só com a tradução ou [INCERTO] se faltar informação."
        )
        for grupo, apoio in (("A", []), ("B", pistas)):
            tarefas.append({
                "id": codigo,
                "grupo": grupo,
                "direcao": direcao,
                "instrucao": pedido,
                "frase": frase,
                "apoio": apoio,
                "cobertura": consulta["cobertura"] if grupo == "B" else None,
            })
    return tarefas
