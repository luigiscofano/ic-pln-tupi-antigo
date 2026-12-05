# Dados e proveniência · Fase 2

[Guia da fase](README.md) · [Conteúdo, schemas e comandos](../../conteudo/ensino/README.md)

## Origem e contratos

| Entidade | Ligações e evidências |
| --- | --- |
| Fonte | ID, edição/commit, licença, atribuição e localizador estável |
| Lema | ID próprio, fonte, localização original, forma bruta e forma NFC |
| Sentido | ID distinto, lema, definição/glosa, idioma e classe quando atestada |
| Exemplo | ID interno, ID externo, texto atestado, forma pedagógica separada, glosa original, tradução revista e endereço fixo |
| Ocorrência | Exemplo, posição, forma do token, lema anotado e sentido apenas quando conferido |
| Revisão | Referência ao item e à sua versão, estado, papel do revisor, decisão e justificativa verificáveis |
| Lição e exercício | Versão, objetivo, passos, opções e respostas por ID, feedback e evidência |

Use o contrato do [conteúdo](../../conteudo/ensino/README.md) para os nomes exatos no código. O app recebe um pacote menor, sem dados privados e sem reproduzir toda a estrutura do trabalho de pesquisa. Identificadores não devem ser recalculados a partir da posição atual da linha num arquivo ordenável. Homógrafos e polissemia exigem registros distintos; mesma forma não torna dois sentidos equivalentes.

## Carvalho–Navarro

O [Colab recuperado](../../acervo/README.md) documenta uma saída de cinco colunas. A inspeção registrada no [guia de curadoria](../../conteudo/ensino/README.md) confirmou os cabeçalhos e as dimensões da versão de cinco colunas; não importou os valores nem validou verbetes. O mapa de **papéis** é:

| Cabeçalho documentado do Colab | Papel no novo fluxo |
| --- | --- |
| TUPI O.O. | Forma lexicográfica original; copiar literalmente para camada de origem autorizada |
| TUPI O.N. | Proposta/variante de grafia; não substituir original ou aprovar automaticamente |
| PTBR | Glosa em português; preservar conteúdo original, inclusive ausência |
| ENUS | Glosa em inglês; manter separada, verificar idioma e sentido |
| EXPLICAÇÃO PTBR | Explicação em português; não promover a tradução oficial pela mera presença |

Antes da importação real, escolha uma versão com o orientador, registre edição do dicionário e da convenção, aba, cabeçalhos reais, versão ou checksum, direitos e responsável pela seleção. Declare o mapa dos cabeçalhos reais no importador. Preserve página e linha/entrada quando conhecidas; não fabrique localizadores de páginas. Não inclua no Git a planilha original nem referências privadas de compartilhamento. Use UTF-8 e NFC como cópia de comparação, nunca para apagar diacríticos ou substituir caracteres fonológicos. Se o CSV for aberto em planilha, neutralize fórmulas só na representação de exportação.

## TuDeT e cotejo com Anchieta

Use como corpus a [versão fixada do Tupinambá–TuDeT](https://github.com/UniversalDependencies/UD_Tupinamba-TuDeT/blob/a2a743c31dde84ad2fbb89935335fe3855d51017/tpn_tudet-ud-test.conllu). Compare com a [edição de 1595 digitalizada pela BBM-USP](https://digital.bbm.usp.br/handle/bbm/4674). Os localizadores abaixo vêm do corpus, **não são confirmação de leitura do fac-símile**:

| Registro | Folha | Ponto de revisão |
| --- | --- | --- |
| [0033.21](https://github.com/UniversalDependencies/UD_Tupinamba-TuDeT/blob/a2a743c31dde84ad2fbb89935335fe3855d51017/tpn_tudet-ud-test.conllu#L7330-L7335) | 21v | Aso ã. Primeiro candidato a uma atividade de reconhecimento, sem gabarito aprovado. |
| [00.3325](https://github.com/UniversalDependencies/UD_Tupinamba-TuDeT/blob/a2a743c31dde84ad2fbb89935335fe3855d51017/tpn_tudet-ud-test.conllu#L7353-L7359) | 25 | Kori temone asomo. Comparação de forma de superfície com o lema `so`; não equivale à frase mais simples. |
| [0033.441](https://github.com/UniversalDependencies/UD_Tupinamba-TuDeT/blob/a2a743c31dde84ad2fbb89935335fe3855d51017/tpn_tudet-ud-test.conllu#L7422-L7427) | 44v | Candidato para extensão. Confirmar leitura, tradução e pertinência didática. |
| [0033.442](https://github.com/UniversalDependencies/UD_Tupinamba-TuDeT/blob/a2a743c31dde84ad2fbb89935335fe3855d51017/tpn_tudet-ud-test.conllu#L7437-L7442) | 44v | Excluir do pacote enquanto singular na glosa e plural exclusivo na anotação permanecerem sem resolução. |

`text_por` e `text_eng` são metadados declarados pelo corpus. Um campo pode conter outro idioma, uma glosa pendente ou só referência de folha. Uma associação lexical deve passar por forma, sentido e fonte. O [TuDeT declara CC BY-SA 4.0](https://universaldependencies.org/treebanks/tpn_tudet/index.html); fontes editoriais, imagem de fac-símile e dados da IC têm direitos a verificar separadamente. Um link não dá licença para copiar o arquivo integral.
