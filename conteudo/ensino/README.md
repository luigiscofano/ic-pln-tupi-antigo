# Fase 2 · Conteúdo didático e curadoria

O motor web lê um pacote estático. A planilha, a fonte histórica e a exportação do OCR **não são gabaritos**. O fluxo é: registro bruto autorizado → candidato → revisão → decisão linguística e de direitos → pacote de distribuição.

| Diretório | Conteúdo |
| --- | --- |
| [fontes](fontes/catalogo.json) | Fontes, versões e situação de distribuição; sem cópia dos acervos |
| [candidatos](candidatos/tudet.json) | Quatro referências de TuDeT para conferência; sem texto reproduzido |
| [schemas](schemas/acervo.v1.schema.json) | Contratos JSON Schema Draft 2020-12 para o acervo e o pacote |
| [fixtures](fixtures/oficina-pt.json) | Amostra autoral sintética em português; não ensina tupi antigo |
| [publicado](publicado/README.md) | Inventário das saídas e limitações de distribuição |

## Comandos (na raiz)

```sh
python -m pip install -r scripts/ensino/requirements.txt
python scripts/ensino/preparar.py validate
python scripts/ensino/preparar.py build
python scripts/ensino/preparar.py audit --out-dir build/ensino
python -m unittest discover -s tests/ensino -v
```

A auditoria produz `inventario.csv`, `auditoria.json` e `RELATORIO.md`. A versão da entrada e seus hashes são registrados na saída. O CSV de inspeção torna inertes células que começariam como fórmulas; o JSON canônico guarda o texto original.

## Mapa da tabela Carvalho–Navarro

A versão inspecionada foi o XLSX de cinco colunas, aba `Dicionario`, modificado em 17/03/2026. A dimensão informada pela aba é 6.951 linhas, incluindo o cabeçalho. Isso **não** é a contagem de verbetes únicos, traduções corretas ou registros aprovados. A inspeção leu apenas o cabeçalho e as dimensões; o arquivo particular e seus valores não estão no repositório.

| Cabeçalho verificado | Campo da camada candidata |
| --- | --- |
| `TUPI O.O.` | Forma de entrada na ortografia original; preserve como veio |
| `TUPI O.N.` | Outra ortografia atribuída à tabela; não declare equivalência sem revisão da transformação |
| `PTBR` | Glosa em português conforme rotulada; valor não validado |
| `ENUS` | Glosa em inglês conforme rotulada; valor não validado |
| `EXPLICAÇÃO PTBR` | Nota explicativa; valor não validado |
| `ID_FONTE_ESTAVEL` | Coluna proposta, **não existe no XLSX**; acrescente a um TSV local depois de conferir as chaves |

### Identificação local antes da importação

Siga o [guia de IDs persistentes](chaves/README.md) para iniciar com uma cópia privada, resolver ambiguidades e atualizar sem perder as chaves. O exemplo parte de uma cópia autorizada e exige uma pasta de destino nova.

```sh
python scripts/ensino/chaves.py iniciar --entrada privado/copia.xlsx --edicao "referencia-local-da-edicao" --mapa conteudo/ensino/fontes/carvalho-navarro-mapa.json --saida privado/v001
```

Guarde o registro e o TSV de cada lote completo. Use `atualizar` nas próximas versões. Se houver pendências, confira o relatório e o modelo de decisões antes de importar. Nunca versione o registro, a planilha, os relatórios ou os candidatos reais.

Veja o [cotejo documental e a verificação local](chaves/cotejo.md) para conferir a reincorporação de candidatos. Na rodada de 11 casos, oito retornaram à cópia privada e três permaneceram em revisão.

Provisione os IDs numa tabela controlada, amarrando cada chave a edição/localização/entrada ou a um ID manual persistente. Não use a ordem atual das linhas nem a escrita da palavra como identidade; homógrafos ficam separados. Exporte um TSV UTF-8 **local** da cópia autorizada, sem sobrescrever o XLSX, e execute:

```sh
python scripts/ensino/preparar.py import-tsv --input privado/v001/candidatos.tsv --column-map conteudo/ensino/fontes/carvalho-navarro-mapa.json --source-id carvalho-navarro --output privado/v001/carvalho-candidatos.json
python scripts/ensino/preparar.py import-conllu --input CAMINHO.conllu --source-id tudet --pin a2a743c31dde84ad2fbb89935335fe3855d51017 --expect-blob 00e2e1b589d4371f64666d8b0c5018032a02b513 --output build/ensino/tudet-candidatos.json
```

Os comandos retêm os valores brutos e calculam SHA-256 do arquivo. O parâmetro `--pin` documenta o commit de origem; obtenha o arquivo daquela versão e use --expect-blob para exigir o blob indicado no [catálogo](fontes/catalogo.json). O hash informado pelo comando não comprova por si só que os bytes vieram do commit alegado. Os artefatos de importação **contêm conteúdo bruto** e devem ficar em área privada ignorada pelo Git. Não passe arquivos privados para a pasta de distribuição.

## Curadoria e publicação

1. Preencha as tabelas normalizadas seguindo o [schema de acervo](schemas/acervo.v1.schema.json). Use uma origem por forma/glosa, IDs persistentes e vínculos explícitos entre lema, sentido, token e frase.
2. Preserve forma bruta e NFC distintas; nenhuma etapa troca automaticamente uma grafia por outra. Para frases, guarde tradução da fonte e tradução revisada em campos diferentes. `text_eng` e `text_por` entram como metadados brutos: podem não conter traduções.
3. Registre decisões consecutivas `candidato → em_revisao → aprovado/rejeitado`, com referência verificável, data e papel do revisor. Uma mudança exige voltar à revisão. O digest é SHA-256 do JSON UTF-8 com chaves ordenadas, sem espaços de separação; a aprovação final precisa referir-se exatamente ao objeto atual.
4. Para um pacote oficial, cada lição, exercício, exemplo e sentido utilizado (e seu lema) passa pela porta de revisão. A fonte precisa de direitos resolvidos, licença, atribuição e versão fixada; a frase usada precisa de localização, forma pedagógica e tradução revisada. As opções erradas e certas fazem parte do objeto aprovado. A execução técnica não substitui autorização ou parecer do orientador.
5. Gere somente para um caminho explícito: `python scripts/ensino/preparar.py build --mode official --input ACERVO.json --output build/ensino/pacote-oficial.json`. O build falha na primeira lição pendente, sem exportação parcial. Não há acervo oficial aprovado neste commit.

## Inventário do TuDeT: contagens reais, não traduções revisadas

O [inventário agregado](fontes/tudet-agregado.json) foi refeito sobre os bytes do blob Git fixado. Dos **581** IDs de sentença, **357** registros têm ao menos um valor não vazio em `text_por`, **573** em `text_eng` e **349** nos dois. Três registros repetem o campo `text_por`. Em `text_eng`, 276 registros têm ao menos um valor inteiro entre parênteses, um indício de referência editorial, não uma classificação revisada. Essas categorias **não** certificam o idioma, a correção ou a utilidade didática de nenhuma glosa.

Para reproduzir sem exportar nenhum texto individual:

```sh
python scripts/ensino/preparar.py audit-conllu --input CAMINHO.conllu --source-id tudet --pin a2a743c31dde84ad2fbb89935335fe3855d51017 --expect-blob 00e2e1b589d4371f64666d8b0c5018032a02b513 --out-dir build/ensino
```

Esse comando exige a identidade do blob e gera JSON, CSV e Markdown com totais e denominadores. O arquivo atribuído ao snapshot não é incorporado ao pacote de lições.
