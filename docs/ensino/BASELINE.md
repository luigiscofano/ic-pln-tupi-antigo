# Linha de base antes da Fase 2

- Repositório: `luigiscofano/ic-pln-tupi-antigo`, revisão de origem `9e2d8590d5c6a0f7ad8337103cd6525b6fab6ca8`, branch `main`.
- Inventário inicial: 57 arquivos rastreados. `tupi/` e `scripts/` contêm importação, normalização, auditoria e ferramentas auxiliares; `data/` contém a amostra de três registros; `acervo/` e `notebooks/` preservam evidência histórica e demonstração. `docs/` documenta os métodos, limites e procedência. `.github/workflows/verificacao.yml` é a verificação preexistente.
- `python -m unittest discover -s tests -v`: 12 testes passaram.
- `python scripts/processar.py data/demo.tsv --saida build`: três registros, dois sinalizados e `linguistic_validation: false`.
- `python scripts/verificar_colab_recuperado.py`: teste com opções de exportação XLSX/CSV e dados sintéticos passou.
- `python scripts/executar_notebooks.py`: não completou neste ambiente porque o kernel local não conseguiu abrir seus sockets ZeroMQ. O executor existente não foi modificado.
