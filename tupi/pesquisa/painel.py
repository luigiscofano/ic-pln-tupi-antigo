"""Gera uma página autônoma e portátil para conferência local."""

import json
from pathlib import Path

from .revisao import identificacao


def gerar_painel(documento: dict, caminho: Path, completo: bool = False) -> None:
    pacote = {
        **identificacao(documento),
        "sem_texto": documento["sem_texto"],
        "linhas": [
            linha for linha in documento["linhas"] if completo or linha["borda"]
        ],
    }
    # O OCR pode conter texto que fecharia o elemento script.
    dados = json.dumps(pacote, ensure_ascii=False).replace("<", "\\u003c")
    modelo = Path(__file__).with_name("painel.html").read_text(encoding="utf-8")
    caminho.write_text(modelo.replace("__PACOTE__", dados), encoding="utf-8")
