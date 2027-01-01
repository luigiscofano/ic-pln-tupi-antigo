# Decisões de implementação e atribuição

[Guia](README.md) · [Direitos e créditos](../../DIREITOS_E_CREDITOS.md)

A primeira busca, em 1º de janeiro de 2027, motivou os testes abaixo.
A segunda busca no mesmo dia não confirmou trabalhos adicionais.
As implementações em Python, HTML e JavaScript são próprias deste projeto.
Não foram copiados código, pesos, imagens, traduções ou bases dos artigos.
O software não reivindica reproduzir os resultados dos autores.

## 1. Entregar o léxico ao modelo antes da tradução

Iaroslav Chelombitko e Mika Hämäläinen.
[Do Rule-Based Tools Help LLMs Translate Endangered Uralic Languages in the Prompt or over MCP?](https://aclanthology.org/2026.iwclul-1.14.pdf).
IWCLUL, ACL, 9–11 dez. 2026.
[UralicMCPBench](https://huggingface.co/datasets/Aragoner/UralicMCPBench).

Na tabela 2, uma pessoa avaliou as traduções de um modelo para inglês.
Das 272 por condição, aceitou 13 sem apoio, 43 com análises no contexto
e 55 com ferramentas. O ganho incluiu recursos linguísticos já disponíveis
nas quatro línguas estudadas. O experimento local isola primeiro a recuperação
lexical. Não implementa MCP. A direção inversa é uma hipótese separada.

## 2. Preservar ambiguidade e representar as formas

Khalid Alnajjar, Mika Hämäläinen, Jack Rueter e Niko Partanen.
[Grounding Encoders and Word Embeddings in FSTs and Dictionaries for Uralic Languages](https://aclanthology.org/2026.iwclul-1.15.pdf).
IWCLUL, ACL, 9–11 dez. 2026.
[LexiBERT indicado pelos autores](https://github.com/mokha/lexibert) ·
[Modelos](https://huggingface.co/khalidmokha).

O trabalho combina grafos de traduções, morfologia e reordenação. O Hits@1
médio vai de 13,9% a 28,8% na predição lexical (tabela 5). Aqui preservamos
classes, variantes autorizadas, expressões e sentidos empatados. Não há
analisador morfológico de Tupi Antigo validado nesta entrega. Importar as regras
urálicas ou usar similaridade gráfica para decidir uma acepção seria injustificado.

## 3. Separar a página física da unidade linguística

Jack Rueter, Olga Erina e Nadezhda Kabaeva.
[On Erzya and Moksha Corpora and Analyzer Development](https://aclanthology.org/2026.iwclul-1.5.pdf).
IWCLUL, ACL, 9–11 dez. 2026.
[Projeto ERME](https://www.kielipankki.fi/corpora/erme/).

As seções 2 e 3 vinculam o texto a páginas de periódicos e registram
continuidade. Adaptamos esse princípio a fragmentos com caixa e localização
na camada do PDF. A regra de caixa alta e ponto é uma hipótese local.
As taxas de tokens desconhecidos do artigo não medem erro de OCR.

## 4. Preservar geometria e distinguir lacunas

Genji Sun, Lei Huang e Shaoming Sun.
[Joint Text and Layout Restoration of Damaged Ancient Chinese Documents With a Multitask Network](https://doi.org/10.1155/int/2157868).
International Journal of Intelligent Systems, 30 dez. 2026.
[Base MTHv2](https://github.com/HCIILAB/MTHv2_Datasets_Release).

O estudo combina candidatos e posições com danos simulados em páginas chinesas.
A camada textual de um PDF não oferece por si só as alternativas do reconhecedor.
Guardamos a geometria e deixamos lacunas para revisão. Não inventamos
confianças nem recuperamos trechos ausentes por geração automática.

## 5. Identificar variedade e época

Eduardo de Almeida Navarro e Rodrigo Godinho Trevisan.
[As dificuldades da vida de um missionário na Amazônia colonial](https://jornal.usp.br/wp-content/uploads/2026/12/6-textos-Eduardo-Navarro.pdf).
Revista USP 151, edição divulgada em 17 dez. 2026.

O manuscrito em língua geral amazônica do século XVIII serve para discutir
variação histórica. O filtro do piloto aceita apenas a declaração explícita
de Tupi Antigo (`tpn`). O material histórico não foi importado como corpus
paralelo. A variedade deve ser verificada por uma pessoa especialista.

## Componentes usados

- [openpyxl](https://openpyxl.readthedocs.io/) já era dependência do projeto.
  Lê a planilha sem recalcular fórmulas.
- [Poppler](https://poppler.freedesktop.org/) fornece o executável externo
  `pdftotext`. Ele não é distribuído aqui. A extração usa a saída bbox-layout.
- O mapa de colunas, a auditoria e a distância de edição vêm do próprio
  repositório. Consulte [procedência](../PROCEDENCIA.md) e
  [parcerias](../PARCERIAS.md) para os créditos anteriores.
