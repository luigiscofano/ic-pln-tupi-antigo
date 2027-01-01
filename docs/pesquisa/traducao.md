# Apoio lexical e avaliação cega

[Fluxo completo](README.md) · [Comandos com dados fictícios](../../exemplos/pesquisa/README.md)

## Curadoria antes do ensaio

Copie o formato de `exemplos/pesquisa/escolhas.json` e substitua todos os
valores. Use `registro` de `registros.jsonl` e crie um ID editorial permanente
por acepção. Registre o local verificado na fonte, classe, glosa contida
na célula PTBR, variedade e referência à decisão humana. Marque uso local
somente se autorizado. `incluir_variante` é opcional e exige revisão separada.
As declarações são controles de entrada. O programa não autentica revisores.

```sh
python -m tupi.pesquisa selecionar build/base/registros.jsonl privado/escolhas.json --saida build/lexico
python -m tupi.pesquisa preparar build/lexico/lexico.json privado/casos.json --direcao tpn-pt --saida build/lote
```

O índice preserva acentos e marcas combinantes. A busca usa a expressão mais
longa e devolve todas as acepções empatadas. Considera grafia revista apenas
na entrada em Tupi. Para português, procura a glosa completa. Não infere
flexão, segmentação de morfemas ou sentido correto. Cobertura é a fração de
tokens alcançados, não a qualidade da tradução.

## Desenho do estudo

1. Separe 30 frases autênticas por direção, estratificadas por extensão,
   ambiguidade e fenômeno gramatical. Use corpora e direitos documentados.
   Não use exemplos já fornecidos ao modelo como respostas de referência.
   Faça lotes independentes `tpn-pt` e `pt-tpn`. Reporte-os separadamente.
2. Prepare os mesmos casos nos grupos A (sem apoio) e B (com apoio lexical).
   Em `tarefas.json`, envie ao mesmo modelo local autorizado apenas
   `instrucao`, `frase` e `apoio`. Não inclua ID, grupo ou cobertura.
   Registre modelo, versão, parâmetros, data e semente. A ferramenta prepara
   os pedidos, não chama um modelo nem autentica uma API. Registre a saída
   literal no molde `respostas.json`. Use [INCERTO] para uma abstenção.
3. Gere a ficha com o comando abaixo. Entregue ao avaliador apenas
   `ficha.json` e a referência independente de cada frase. Mantenha
   a chave e a semente separadas. Não use a mesma pessoa para executar e
   avaliar se ela conhecer os grupos.
4. Atribua 0 para ausência ou resposta desconexa, 1 para sentido dominante
   incorreto, 2 para preservação parcial, 3 para sentido adequado com erro
   pequeno e 4 para tradução plenamente adequada. Registre negação, pessoa,
   omissão, erro de acepção e invenção em `observacao`. Confira os IDs.
5. A apuração aprova notas 3 e 4, calcula a diferença B menos A em pontos
   percentuais e conta os pares discordantes. Uma melhora de 10 pontos sem
   aumento de invenções é um critério exploratório. Revise as observações
   manualmente. Com 30 frases, três aprovações líquidas já atingem o limiar.
   Isso não constitui evidência conclusiva nem uma meta de produção.

```sh
python -m tupi.pesquisa cegar build/lote/tarefas.json build/lote/respostas.json --semente 42 --saida build/avaliacao
python -m tupi.pesquisa apurar build/avaliacao/chave.json privado/notas.json --saida build/resultado
```

Guarde cada lote, versão do léxico e respostas em sua própria pasta.
A cegagem remove rótulos explícitos, mas o estilo da resposta pode revelar
a condição. O software não detecta eventual contaminação de dados de treino.
