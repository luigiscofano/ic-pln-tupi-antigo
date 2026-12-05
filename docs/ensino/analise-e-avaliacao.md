# Análise e avaliação · Fase 2

[Guia da fase](README.md) · [Testes e publicação](testes-e-publicacao.md)

## Auditoria reproduzível

```sh
python scripts/ensino/preparar.py audit
```

Consulte os formatos e nomes exatos de saída em [conteúdo](../../conteudo/ensino/README.md). Preserve comando, revisão do código, versão ou hash do arquivo de entrada, universo analisado, motivos de exclusão e limitações no relatório. A demonstração calcula estatísticas do pequeno conjunto sintético. Não extrapole para o dicionário completo.

| Indicador | Unidade ou denominador |
| --- | --- |
| Cobertura de origem e glosa | Registros da fonte analisada; estratifique por tipo e idioma |
| Campos preenchidos e realmente aprovados | Total de campos esperados ou itens elegíveis; reporte categorias separadas |
| Funil importado → elegível → revisado → aprovado → usado | Conte unidades únicas por etapa e por tipo; excluídos com motivo |
| Erros de estrutura | Total de registros auditados; detalhe Unicode, licença, referência e correspondência |
| Reuso pedagógico | Total de lemas e sentidos distintos referidos em cada lição e por exercício |
| Acordo entre revisores | Total de itens efetivamente avaliados pelos dois; se não houver revisão dupla, não calcule |

Para um conjunto real maior, estratifique a amostra por fonte, tipo de falha e classe de item. Registre a regra de seleção e, se aleatória, sua semente. Quando houver revisões independentes, registre discordâncias e adjudicação; kappa só faz sentido com categorias comparáveis, amostra e distribuição documentadas. Na Fase 1, CER/WER com referência alinhada avaliam fidelidade textual; não devem medir tradução ou sucesso pedagógico.

## Resultado da demonstração

Executado com `oficina-pt-0.1.0`: 1 fonte sintética, 6 lemas, 6 sentidos, 3 exemplos, 1 ocorrência vinculada, 1 lição e 6 exercícios. O inventário conta 23 entidades de conteúdo (a fonte não entra no total). **Zero itens aprovados ou disponíveis para lições oficiais.** São contagens da fixture em português, não contagens da planilha Carvalho–Navarro nem do TuDeT.

SHA-256 dos dados canônicos: `70753229f81527e3124035168ba9963ff0ca53b54fc2ae02dadb4ad2793bd6f4`. Os relatórios gerados em JSON, CSV e Markdown permitem recalcular e conferir os denominadores e impedimentos. Uma alteração na fixture produz uma versão ou um hash diferente.

## Usabilidade e aprendizagem

Roteiro individual de usabilidade: (1) localizar a lição; (2) resolver e corrigir um exercício; (3) consultar a fonte; (4) retomar após recarregar. Quando aprovado o teste humano, registrar conclusão, erros de interação e comentários autorizados, minimizando dados. Verificação de software com resultados sintéticos não exige simular participantes.

Para aprendizagem, desenhe antes um pré/pós-teste com itens paralelos e critérios definidos; quando possível, avalie retenção e explicite viés de seleção, familiaridade e tamanho da amostra. Piloto não é evidência causal de eficácia. Nenhum recrutamento, coleta, analytics ou experimento antes de consentimento e alinhamento institucional aplicável.

### Leitura exploratória do corpus TuDeT

Na revisão fixada, a auditoria reproduzível encontrou **581 registros**. Entre eles, 357 têm algum valor não vazio em `text_por`, 573 em `text_eng` e 349 nos dois. Entre os campos em inglês, 276 registros têm valor totalmente entre parênteses, um sinal de triagem, não uma classificação linguística. A origem e a impressão digital estão na [contagem agregada](../../conteudo/ensino/fontes/tudet-agregado.json). Esses números não são totais de traduções, de frases revisadas ou de exemplos aptos ao app. O comando `audit-conllu` trabalha sobre uma cópia verificada e exporta apenas contagens.
