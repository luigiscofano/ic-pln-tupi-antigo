# Do PDF à avaliação do tradutor

[Início](../../README.md) · [Demonstração](../../exemplos/pesquisa/README.md) ·
[Protocolo de tradução](traducao.md) · [Fontes e decisões](referencias.md)

O laboratório adiciona uma etapa de investigação à Fase 1. Não altera a
publicação do curso. Todo o material histórico continua fora do Git.
A pasta `build/` é ignorada, mas não é criptografada. Guarde resultados
reais em armazenamento restrito e não os anexe a PRs ou à CI.

## Caminho curto

Com Python 3.12 e os requisitos do projeto, rode na raiz:

```sh
python -m unittest discover -s tests -v
python -m tupi.pesquisa --help
python -m tupi.pesquisa base data/demo.tsv --saida build/amostra
```

Para experimentar as duas direções sem arquivos externos, use a
[demonstração fictícia](../../exemplos/pesquisa/README.md). Cada comando
exige uma pasta de saída nova. Se houver falha, escolha outra pasta ao repetir.

## 1. Organizar a camada de texto

Instale o Poppler e confira `pdftotext -v`. Use cópias locais autorizadas.
Os índices são páginas do arquivo PDF, começando em 1. Confira a paginação
da sua edição antes de escolher um intervalo. Exemplo para um recorte pequeno:

```sh
python -m tupi.pesquisa pdf privado/obra.pdf --inicio 11 --fim 14 --completo --saida build/pdf
```

- A extração lê a camada textual já existente. Uma página sem texto aparece
  em `sem_texto`. Nesse caso, confira a imagem e faça um OCR separado.
- Em uma coluna, a ordem é altura e depois posição horizontal. Para duas
  colunas, use por exemplo `--corte 0.5` apenas se a divisão for central.
  Linhas que cruzam o corte recebem um aviso. Cabeçalhos não são removidos.
- `paginas.json` preserva o SHA-256 do PDF, intervalo, corte e local
  `página:coluna:linha`. As caixas seguem as coordenadas do Poppler em pontos.
  A linha é uma reconstrução das palavras com espaços, não uma transcrição
  diplomática. Guarde a versão do Poppler e o JSON usado na revisão.
- O início proposto exige uma forma em caixa alta antes de ponto.
  Um rótulo gramatical conhecido pode ser sugerido no texto restante.
  Pontuação espúria, linhas partidas, cabeçalhos e erros de caixa afetam a regra.
  Definições, exemplos e acepções não são separados automaticamente.

## 2. Conferir bordas e recompor entradas

Abra `revisar.html` no navegador local e mantenha o original ao lado.
Sem `--completo` aparecem as três primeiras e últimas linhas de cada coluna.
Esse recorte serve para triagem. Use o painel completo para tratar o interior.
É possível importar decisões do recorte no painel completo da mesma extração.
O painel não envia dados. Exporte o JSON antes de fechar.

| Decisão | Efeito |
| --- | --- |
| Início | Abre um grupo de fragmentos |
| Continuar | Anexa ao grupo em andamento, sem remover hífen |
| Ignorar | Pula um cabeçalho ou ruído confirmado e mantém a continuidade |
| Isolar ou deixar pendente | Interrompe o grupo |

Para um verbete que atravessa a página, marque o início, as continuações e
todos os cabeçalhos ou rodapés intermediários. A primeira linha da página
seguinte só é anexada se explicitamente marcada. Sem início, a continuação
é rejeitada. Não há junção entre páginas não consecutivas.

```sh
python -m tupi.pesquisa revisar build/pdf/paginas.json privado/revisao.json --saida build/revista
```

Em `fragmentos.json`, a leitura e a transcrição são campos independentes.
O grupo continua pendente de validação. Em `metricas.json`, o F1 dos inícios
é 2VP / (2VP + FP + FN), apenas nas linhas classificadas e não isoladas.
O CER em NFC soma edições e divide pelo total de caracteres transcritos.
Para incluir uma leitura correta no denominador, transcreva-a também.
A exatidão das linhas com diacríticos mede a linha inteira, não só os sinais.
Sem denominador, a medida é nula. Uma entrada totalmente omitida pelo OCR
precisa de inventário visual separado. O F1 por linha não mede essa omissão.

## 3. Cruzar a planilha com o PDF

```sh
python -m tupi.pesquisa base privado/base.xlsx --aba Dicionario --documento build/pdf/paginas.json --saida build/base
```

O mapa [Carvalho–Navarro](../../conteudo/ensino/fontes/carvalho-navarro-mapa.json)
define os cinco cabeçalhos. Original, variante, glosas e explicação ficam
separados. As linhas são localizadas por SHA-256, aba e número da linha.
Esse localizador muda quando o arquivo muda. Nunca o use como ID permanente
de acepção. Células de fórmula ou erro são sinalizadas e bloqueiam a seleção.

- `registros.jsonl` conserva os textos. A página da obra continua desconhecida
  para uma linha do XLSX. `auditoria.json` relaciona os alertas por ID.
- `fila.html` organiza as linhas com alertas por prioridade. Filtre por
  problema ou localizador. A fila não contém glosas nem substitui a tabela.
- `cotejo.json` lista candidatos com igualdade em NFC, sem remover acentos.
  Se houver repetição em uma das fontes, o caso é ambíguo. Se a busca exata
  falhar, uma segunda tentativa ignora somente espaços adjacentes a hífens.
  Nenhuma correspondência confirma identidade, classe ou sentido.
- Para examinar o recorte integral usado na pesquisa, substitua o intervalo
  por 11 a 322 na cópia correspondente e omita `--completo` para gerar só bordas.

## 4. Escolher sentidos e avaliar

Siga o [protocolo A/B](traducao.md). Nenhum alerta, decisão do painel ou
correspondência na planilha aprova material didático. A publicação continua
submetida ao [protocolo da Fase 2](../ensino/protocolo-de-revisao.md).

## Piloto de fronteiras

Fixe a versão do PDF. Reserve oito transições consecutivas de páginas para
ajustar a regra e outras 20, sem páginas compartilhadas, para teste. Antes
de olhar as sugestões, anote visualmente o primeiro e o último verbete,
continuações, colunas e entradas ausentes. Compare a contagem por página
isolada com a reconstrução por fragmentos. Registre perdas, junções indevidas,
F1 de início e CER. Conte omissões totais separadamente. Como critério inicial,
busque reduzir as perdas em pelo menos 25% sem novas junções incorretas.
Se não houver perdas no controle, reporte a contagem e amplie a amostra.
