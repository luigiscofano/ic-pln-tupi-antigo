# Cotejo documental da tabela Carvalho–Navarro

Na rodada de 11 pendências, **oito entradas voltaram à cópia de trabalho com seus IDs originais**. Três ficaram fora da importação por incerteza gráfica. A base passou de 7.621 para 7.629 candidatos. A aprovação linguística e a autorização para uso didático continuam sendo etapas separadas.

| Controle da rodada | Resultado |
| --- | ---: |
| Casos examinados | 11 |
| Candidatos reincorporados | 8 |
| Casos reservados à revisão humana | 3 |
| Registros anteriores preservados integralmente | 7.621 |
| IDs criados nesta rodada | 0 |
| Candidatos após a importação | 7.629 |
| Células verificadas, incluindo a chave | 45.774 |

Esses totais descrevem uma rodada específica. A tabela inicial de 6.950 registros serve de referência para recuperar os IDs. A consolidada anterior já inclui outras recuperações e tem uma contagem própria.

## Critérios de leitura

O cotejo foi assistido por IA. Cada caso foi comparado com a página digitalizada, as convenções do autor e verbetes relacionados. A leitura de outras obras ajudou a conferir os sentidos. Cada autor pode usar uma ortografia diferente, por isso a grafia de uma fonte externa não basta para decidir um sinal ambíguo no fac-símile.

- **Transcrição.** Registrar o que se lê na fonte e documentar sinais sobrepostos. Conservar vazia uma tradução ausente no original.
- **Busca.** Identificar separadamente regularizações, propostas de emenda e glosas complementares. Manter o vínculo com o trecho original.
- **Identidade.** Recuperar a chave da tabela inicial por vínculo documental. Uma grafia comum a dois registros não autoriza fundi-los. Conferir a numeração de acepções na legenda da obra.
- **Dúvida persistente.** Reservar o ID, guardar o recorte e a pergunta na fila privada. Nesta rodada, dois casos compartilham a dúvida sobre um sinal elevado e o terceiro envolve segmentação e diacrítico.

As fontes consultadas incluem Moacyr Ribeiro de Carvalho, *Dicionário tupi (antigo) português* (1987), A. Lemos Barbosa, *Curso de Tupi Antigo*, §§ 160–161, o [Vocabulário Português-Brasílico, organizado por Plínio Ayrosa](https://www.obrasraras.usp.br/xmlui/bitstream/handle/123456789/8905/Etnografia_E_Tupi_Guarani_n-21_1951.pdf?sequence=1) (USP, 1951) e Eduardo de Almeida Navarro, *Dicionário de Tupi Antigo* (2013). Os localizadores e as justificativas por entrada ficam com o material privado.

## Como verificar uma rodada

O [verificador](../../../scripts/ensino/cotejo.py) é somente de leitura. Ele usa o [mapa da fonte](../fontes/carvalho-navarro-mapa.json), o registro produzido por [chaves.py](README.md) e o importador de ensino em memória. O comando não acessa a rede nem grava o acervo.

Na raiz do repositório, use Python 3.12 e instale as dependências em um ambiente virtual.

```sh
python -m pip install -r scripts/ensino/requirements.txt
python -m unittest discover -s tests/ensino -p test_cotejo.py -v
```

Os [testes](../../../tests/ensino/test_cotejo.py) criam um lote fictício em pasta temporária. Incluem homógrafos, reordenação, célula multilinha, tradução vazia, fila incompleta, alteração indevida e tentativa de aprovação. Podem ser executados sem a base real.

### Reprodução com acesso autorizado

Mantenha as entradas privadas fora do repositório. No exemplo, as pastas irmãs `antes` e `rodada` ficam em `../privado/`. Use os diretórios extraídos das cópias privadas e ajuste os caminhos se necessário. Não acrescente as oito linhas outra vez à base atual.

```sh
python -m scripts.ensino.cotejo --original ../privado/antes/original --anterior ../privado/antes/consolidada --atual ../privado/rodada/base --analise ../privado/rodada/analise-11.tsv --adicoes ../privado/rodada/adicoes-8.tsv --pendentes ../privado/rodada/pendentes-3.tsv
```

| Argumento | Entrada esperada |
| --- | --- |
| `--original` | Pasta com a primeira tabela identificada na ordem inicial, sem linhas vazias intercaladas |
| `--anterior` | Pasta da consolidada imediatamente anterior |
| `--atual` | Pasta da versão gerada por `chaves.py atualizar` a partir da anterior |
| `--analise` | TSV com `id`, `linha`, `pdf`, `estado`, `lema`, `glosa_fonte` e `pergunta` |
| `--adicoes` | TSV das reincorporações com as seis colunas do mapa e ao menos um registro |
| `--pendentes` | TSV com `ID_FONTE_ESTAVEL`, `linha`, `pagina_pdf`, `glosa_fonte` e `decisao_em_aberto`. Se a fila estiver vazia, manter o cabeçalho |

Cada pasta de versão contém `candidatos.tsv` e `registro.json`. Salve os TSV em UTF-8, com tabulação e aspas para proteger células multilinha. Em `linha`, conte os registros da tabela inicial a partir de 2, com o cabeçalho em 1. As posições são usadas apenas para conferir a localização no original.

Use `candidato` para reincorporações com pergunta vazia e `revisão humana` para os casos com pergunta aberta. O conjunto em análise precisa estar ausente da versão anterior. A ferramenta destina-se a rodadas que só reincorporam entradas, sem editar os demais registros.

## Como interpretar a saída

O código de saída 0 indica que os registros e os TSV conferem, a linhagem é válida, a partição dos casos está completa e o importador preservou chaves, conteúdo e estado de candidato. O JSON impresso traz apenas totais calculados. O código 1 indica falha de leitura ou divergência e o código 2 indica erro nos argumentos.

A conferência automática não examina imagens, avalia traduções ou autentica a autoria dos registros. A evidência por entrada, as tabelas, os IDs, os relatórios, os arquivos de notas e os recortes permanecem privados. As decisões linguísticas seguem o [protocolo de revisão](../../../docs/ensino/protocolo-de-revisao.md).
