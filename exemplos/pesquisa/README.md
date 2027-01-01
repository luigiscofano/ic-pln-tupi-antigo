# Demonstração de laboratório

Todos os valores são artificiais, inclusive decisões e respostas. O campo
`tpn` testa a barreira de variedade. Nenhum registro é evidência sobre a língua.
Use Python 3.12 na raiz do projeto, com os requisitos da Fase 1 instalados.

```sh
python -m tupi.pesquisa base data/demo.tsv --saida build/demo
python -m tupi.pesquisa selecionar build/demo/registros.jsonl exemplos/pesquisa/escolhas.json --saida build/selecionado
python -m tupi.pesquisa preparar build/selecionado/lexico.json exemplos/pesquisa/casos.json --direcao tpn-pt --saida build/lote
python -m tupi.pesquisa preparar build/selecionado/lexico.json exemplos/pesquisa/casos-pt.json --direcao pt-tpn --saida build/inverso
python -m tupi.pesquisa cegar build/lote/tarefas.json exemplos/pesquisa/respostas.json --semente 42 --saida build/avaliacao
```

O primeiro lote tem quatro tarefas. O inverso tem duas. A expressão com três
palavras em português deve ser recuperada inteira. Na consulta direta, o til
decomposto deve encontrar os dois sentidos, sem decidir entre eles.

Copie `build/avaliacao/ficha.json` para `build/notas.json` e atribua uma nota
inteira entre 0 e 4 a cada item. Para um teste mecânico, use 3 em todos.
O resultado esperado nessa simulação é uma diferença de zero ponto percentual.

```sh
python -m tupi.pesquisa apurar build/avaliacao/chave.json build/notas.json --saida build/apuracao
```

Escolha novos diretórios para repetir o teste. A execução não sobrescreve
rodadas anteriores. [Protocolo de pesquisa](../../docs/pesquisa/traducao.md).
