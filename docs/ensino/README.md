# Fase 2 · Ensino interativo de Tupi Antigo

[Início do projeto](../../README.md) · [Fase 1](../METODOLOGIA.md) · [Índice de documentação](../README.md)

O piloto testa o caminho entre uma fonte, uma decisão linguística documentada e um exercício curto. Dialoga com o [Bilingo](https://gpadpoll.github.io/bilingo-portal/) e com o [artigo de Gustavo Polleti no PROPOR 2024](https://aclanthology.org/2024.propor-2.5/), cuja prova de conceito trata de **Guajajara**. Não reutiliza esse conteúdo como material de tupi antigo.

## Executar o piloto

A partir da raiz do repositório, com as dependências de Python e Node já instaladas:

```sh
python -m pip install -r scripts/ensino/requirements.txt
python scripts/ensino/preparar.py build
python scripts/ensino/preparar.py audit
cd apps/ensino-web
npm run dev
```

Abra a URL informada pelo terminal (por padrão, http://127.0.0.1:4173/). Comece a lição, selecione ou ordene os itens, verifique a resposta, consulte a fonte da atividade e volte ao mesmo exercício após recarregar. O progresso fica nesse navegador, sem conta. A [documentação do app](../../apps/ensino-web/README.md) tem os comandos do frontend; o [guia de conteúdo](../../conteudo/ensino/README.md) explica dependências, entradas e saídas do Python.

## Prévia visual

Capturas do aplicativo executado com a fixture sintética. Não representam um curso publicado nem um exemplo histórico revisado.

| Computador | Celular |
| --- | --- |
| [Tela de exercício](imagens/licao-desktop.png) | [Tela de exercício](imagens/licao-celular.png) |

## O que a prévia não demonstra

- Nenhuma frase ou lição sintética constitui evidência de tupi antigo.
- Não houve teste de aprendizagem em participantes neste piloto técnico.
- A vinculação das entradas históricas, a grafia didática, os gabaritos e a autorização de distribuição são decisões da curadoria.
- Um pacote oficial só pode ser gerado com conteúdo, revisões e direitos documentados. Não há publicação no Pages como consequência de um build local.

| Guia | Pergunta |
| --- | --- |
| [Arquitetura](arquitetura.md) | Por onde passam fonte, dados, exercício e progresso? |
| [Produto e pedagogia](produto-e-pedagogia.md) | Qual é a lição mínima e como avaliar uma resposta? |
| [Design e acessibilidade](design-e-acessibilidade.md) | Como garantir leitura e controle no computador e no celular? |
| [Dados e proveniência](dados-e-proveniencia.md) | Como rastrear e reproduzir os exemplos? |
| [Protocolo de revisão](protocolo-de-revisao.md) | Quem pode promover um candidato para uso didático? |
| [Análise e avaliação](analise-e-avaliacao.md) | O que medir, com qual denominador e quais limites? |
| [Testes e publicação](testes-e-publicacao.md) | O que deve passar antes de um PR ou release? |
| [Roteiro SIICUSP](roteiro-siicusp.md) | Como demonstrar o fluxo sem exagerar os resultados? |
| [Decisão 0001](decisoes/0001-piloto-estatico.md) | Por que estático, local e sem IA no exercício? |

## Evidências reproduzidas

[Amostra sintética e validação](evidencias/RELATORIO.md) · [Contagens de metadados do TuDeT](evidencias/TUDET-AGREGADO.md) · [Testes no navegador](testes-e-publicacao.md).
