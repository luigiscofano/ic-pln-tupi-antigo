# Chaves locais para a tabela Carvalho–Navarro

A ferramenta acrescenta `ID_FONTE_ESTAVEL` a uma cópia TSV e mantém um registro de identidade separado. A chave representa uma entrada da fonte. Ela não certifica grafia, sentido, tradução, permissão de distribuição ou aprovação do orientador.

**Guarde o registro e o TSV da última execução completa.** Use `iniciar` só para a primeira versão de uma edição. Para as seguintes use `atualizar`. Repetir `iniciar` sem a coluna de IDs cria uma série independente de chaves aleatórias.

## Experimente com dados fictícios

Abra um terminal na raiz do repositório e use Python 3.10 ou mais recente. No Windows, pode substituir `python` por `py -3`. O modo TSV usa apenas a biblioteca padrão. O pacote não faz chamadas de rede.

```sh
python scripts/ensino/chaves.py iniciar --entrada conteudo/ensino/chaves/exemplos/inicial.tsv --edicao "Oficina fictícia" --saida privado/demo-01
python scripts/ensino/chaves.py atualizar --entrada conteudo/ensino/chaves/exemplos/reordenado.tsv --registro privado/demo-01/registro.json --saida privado/demo-02
```

O exemplo contém três registros em português. As duas linhas de “manga” permanecem distintas e a última contém acento decomposto, aspas, tabulação e quebra de linha. Confira em `privado/demo-02/relatorio.json` que `por_origem.correspondencia_exata` é 3. Os mesmos três IDs acompanham os registros após a inversão de ordem.

| Código de saída | Resultado |
| --- | --- |
| 0 | Lote completo com `candidatos.tsv`, `registro.json` e `relatorio.json`. Confira os avisos antes da importação. |
| 2 | Há pendências. A pasta contém apenas `relatorio.json` e `pendencias.json`. O registro anterior continua valendo. |
| 1 | Erro de leitura, formato, integridade ou destino. O analisador de argumentos também pode retornar 2 para sintaxe inválida, sem criar lote. |

O destino precisa ser uma pasta nova. Cada arquivo é criado de forma exclusiva. Em caso de interrupção, descarte a saída parcial e use outro destino. O relatório é escrito por último. Considere uma execução completa apenas com retorno 0 e `estado` igual a `completo`.

## Trabalhe com uma cópia privada

1. Escolha uma cópia autorizada. Deixe o original intacto, registre a edição e a convenção ortográfica conhecidas, a versão, o responsável e os direitos. Use uma pasta local com acesso restrito, distante de pastas públicas e de sincronização automática. Na raiz do repositório inspecionado, `privado/` é ignorada pelo Git. Confirme isso na sua cópia antes de usá-la.
2. Para XLSX, instale a dependência em um ambiente Python de sua escolha. A instalação pode exigir internet. A leitura usa a aba `Dicionario` por padrão e não salva a planilha.
3. Nos exemplos abaixo, troque os caminhos e o rótulo da edição por referências que você verificou. O argumento opcional `--mapa` exige igualdade com os seis campos verificados no código. Uma divergência interrompe o processamento.

```sh
python -m pip install -r scripts/ensino/requirements.txt
python scripts/ensino/chaves.py iniciar --entrada privado/copia.xlsx --aba Dicionario --edicao "referencia-local-da-edicao" --mapa conteudo/ensino/fontes/carvalho-navarro-mapa.json --saida privado/v001
```

Para a próxima versão, prefira trabalhar em uma cópia do TSV com os IDs intactos e enviar **o conjunto completo** de registros da mesma edição. Confira os ausentes no relatório. Um recorte marcaria como inativos todos os IDs omitidos.

```sh
python scripts/ensino/chaves.py atualizar --entrada privado/revisao.tsv --registro privado/v001/registro.json --saida privado/v002
```

Cada versão registra o SHA-256 dos bytes da entrada, a aba quando aplicável, o mapa, a edição e o vínculo com o registro anterior. O registro completo inclui o hash do TSV e um resumo de integridade de seu próprio conteúdo, excluído o campo `sha256`. O resumo detecta alterações acidentais e não comprova autoria. Mantenha as versões anteriores e faça backup privado. Para uma edição diferente, abra uma série separada.

### Conferência opcional de textos reconhecidos como fórmulas

Se você já possui uma transcrição literal autorizada da mesma versão, pode usá-la para conferir os campos que o Excel gravou como fórmulas ou erros. O parâmetro `--espelho` está disponível apenas na primeira carga XLSX sem IDs. A aba `Originais` do segundo arquivo precisa ter a coluna `Inicial` com o número da linha na cópia de origem, seguida dos cinco cabeçalhos originais na ordem do mapa. O restante do segundo arquivo não é importado.

```sh
python scripts/ensino/chaves.py iniciar --entrada privado/copia.xlsx --edicao "referencia-local-da-edicao" --espelho privado/copia-de-conferencia.xlsx --saida privado/cotejo
```

O cotejo exige todas as linhas, na mesma ordem, e correspondência literal de cada campo, incluindo o sinal de igual. Fórmula, erro, ausência ou divergência no espelho abortam a execução. Se tudo coincidir, o relatório guarda o hash do espelho e o aviso `literal_conferido_no_espelho`. A conferência atesta somente que a transcrição preservou o texto. Os demais bloqueios continuam ativos. Sem espelho, inspecione as pendências no fluxo usual.

## Regras de identidade

| Situação | Conduta |
| --- | --- |
| Primeira carga sem ID, cinco campos únicos | Gera uma chave persistente `cn-` seguida de UUID4. A linha e o lema nunca entram na geração da chave. |
| Mesma forma NFC, glosas ou outros campos distintos | Preserva cada entrada. O aviso `forma_nfc_repetida` serve para triagem. Não classifica a relação entre os sentidos. |
| Cinco campos idênticos | Mantém os IDs explícitos distintos. As ocorrências sem chave ficam pendentes. Nunca funde ou descarta uma delas. |
| Atualização com ID conhecido e ativo | Mantém a chave. Alterações de conteúdo geram aviso. Mudança na forma NFC ou coincidência com outro conteúdo registrado exige conferência do vínculo quando o conteúdo mudou. |
| Atualização sem ID | Recupera uma chave apenas em correspondência exata dos cinco campos, única dos dois lados, ativa e livre. Uma nova linha, uma edição ou uma correspondência ambígua exige decisão. |
| ID novo explícito na atualização ou inativo reaparecendo | Exige confirmar o ID presente. Uma chave ausente fica inativa no registro, reservada para a entrada anterior. |
| ID repetido, com espaços externos ou caracteres de controle | Recusa o lote. Confira a cópia e as referências antes de reexecutar. Uma célula de ID realmente vazia é tratada como ausência de ID. |

A assinatura para comparação é o SHA-256 do vetor ordenado dos cinco textos brutos serializado em JSON compacto UTF-8. A forma NFC tem um resumo separado que auxilia a triagem. Os hashes não são IDs. Uma troca real entre duas entradas indistinguíveis pelos cinco campos é indetectável sem evidência externa. Preserve o TSV com IDs e os localizadores conferidos. Nunca presuma que uma posição da planilha indique a página do dicionário.

## Resolver pendências

```sh
python scripts/ensino/chaves.py iniciar --entrada conteudo/ensino/chaves/exemplos/ambiguo.tsv --edicao "Oficina duplicatas" --saida privado/triagem
```

O retorno 2 é esperado. Em um editor de texto, salve uma cópia de `privado/triagem/pendencias.json` como `privado/decisoes.json`. Preserve `lote` e cada `linha`. O lote vincula as decisões aos bytes, à aba, à edição, ao mapa e ao registro anterior. Mudou a entrada ou a base? Gere uma nova triagem.

Consulte `linhas` em `relatorio.json`. Cada número localiza a linha física inicial do registro na entrada exata, inclusive quando uma célula ocupa várias linhas no TSV. As sugestões são limitadas a 20 IDs por linha, com o total indicado. Podem incluir IDs já ocupados ou inativos. Confira a fonte antes de escolher.

No exemplo fictício, suponha que duas fichas externas distintas tenham sido verificadas. Substitua apenas o valor de `decisoes` pelo vetor abaixo.

```json
[
  {"linha": 2, "acao": "novo", "id": "ficha-a", "motivo": "Ficha fictícia A conferida"},
  {"linha": 3, "acao": "novo", "id": "ficha-b", "motivo": "Ficha fictícia B conferida"}
]
```

```sh
python scripts/ensino/chaves.py iniciar --entrada conteudo/ensino/chaves/exemplos/ambiguo.tsv --edicao "Oficina duplicatas" --decisoes privado/decisoes.json --saida privado/resolvido
```

| Ação | Quando usar |
| --- | --- |
| `novo` | A linha não tem ID e há evidência de uma nova entrada. Informe uma chave inédita ou deixe `id` como `""` para gerar UUID. |
| `vincular` | A linha não tem ID e pertence a uma entrada anterior. Informe o ID existente, inclusive se estiver inativo. |
| `manter` | A linha já tem ID explícito e você conferiu o vínculo. Preserve o ID que veio preenchido. Se ele estiver incorreto, corrija uma cópia e refaça a triagem. |

Registre uma justificativa verificável em `motivo`. Se o caso não estiver resolvido, mantenha o lote pendente. Para resolver uma atualização, repita o comando `atualizar` com a mesma entrada e o mesmo registro anterior, acrescentando `--decisoes` e usando uma pasta nova. IDs duplicados continuam proibidos após as decisões. A justificativa registra somente a identificação.

## Fidelidade e privacidade

- Espera os nomes exatos `TUPI O.O.`, `TUPI O.N.`, `PTBR`, `ENUS`, `EXPLICAÇÃO PTBR` e, opcionalmente, `ID_FONTE_ESTAVEL`, em qualquer ordem. Recusa colunas extras, duplicadas ou ausentes. A saída segue a ordem desta lista, com a chave no fim.
- Lê TSV em UTF-8 com ou sem BOM. Escreve UTF-8 sem BOM, tabulação, aspas duplas e terminador CRLF. Preserva espaços, diacríticos, NFD, células vazias, tabulações e quebras internas. Ignora linhas totalmente vazias e lista suas posições. Avisa sobre forma ausente. Recusa linhas com apenas ID ou espaços, NUL e campos acima de 131.072 caracteres.
- Aceita células XLSX de texto ou vazias. Células numéricas e datas exigem uma cópia textual conferida para evitar conversões silenciosas. Fórmulas e erros XLSX exigem decisão para manter o literal e são recusados na chave. Não há avaliação de fórmulas. O TSV não contém a informação de tipo do Excel.
- O aviso `prefixo_de_formula` identifica textos iniciados por `=`, `+`, `-` ou `@` após espaços. **Não abra o TSV bruto diretamente em planilhas.** Use editor de texto ou leitor TSV sem execução de fórmulas. Os valores não recebem apóstrofos artificiais.
- TSV, decisões, relatórios, registros e JSON de importação são privados. Os hashes de formas podem permitir identificar palavras por comparação. Não envie esses arquivos ao GitHub, ao app ou à pasta de distribuição.

## Conferir reincorporações

Se uma revisão recuperou entradas da tabela inicial que estavam ausentes da última consolidada, siga o [roteiro de cotejo](cotejo.md). O verificador compara os IDs, os campos e a fila de revisão com a importação em memória.

## Importar no projeto

Exemplo a partir da raiz do projeto com um lote completo em `privado/v001`. Escolha um caminho **ainda inexistente** para o JSON. O comando do projeto pode sobrescrever a própria saída.

```sh
python -m pip install -r scripts/ensino/requirements.txt
python scripts/ensino/preparar.py import-tsv --input privado/v001/candidatos.tsv --column-map conteudo/ensino/fontes/carvalho-navarro-mapa.json --source-id carvalho-navarro --output privado/v001/importado.json
```

Confira se `inputSha256` coincide com `tsv_sha256`, se a quantidade de `candidates` coincide com `registros` e se todos têm status `candidato`. O projeto transforma a chave em um ID derivado usando o prefixo da fonte e os 20 primeiros dígitos hexadecimais do SHA-256 da **string JSON** da chave. A ferramenta verifica colisões desse ID no lote. Não execute publicação como parte desta etapa.

## Testes

Execute na raiz, com as dependências de ensino instaladas. O fluxo de integração contínua de ensino usa a mesma descoberta de testes.

```sh
python -m pip install -r scripts/ensino/requirements.txt
python -m unittest discover -s tests/ensino -p test_chaves.py -v
python -m unittest discover -s tests/ensino -v
```

O primeiro conjunto tem 19 testes fictícios. Três testes XLSX dependem de openpyxl. Um produz uma planilha de 6.951 linhas com o cabeçalho. Outro chama o importador real em dois TSVs de 6.950 registros fictícios em ordens inversas e compara integralmente os candidatos. A dimensão de uma planilha histórica não determina a quantidade de entradas distintas ou aprovadas. Os testes trabalham em diretórios temporários e não acessam o Drive.

## Arquivos relacionados

- [Guia de curadoria](../README.md) e [mapa das colunas](../fontes/carvalho-navarro-mapa.json).
- [Ferramenta](../../../scripts/ensino/chaves.py), [testes fictícios](../../../tests/ensino/test_chaves.py) e [importador](../../../scripts/ensino/preparar.py).
- [Dados e proveniência](../../../docs/ensino/dados-e-proveniencia.md) e [leitor de pesquisa](../../../tupi/pesquisa/fontes.py). O leitor usa arquivo, aba e linha para localizar uma ocorrência em uma versão. Essa referência pode mudar com o arquivo e não serve como chave permanente.
