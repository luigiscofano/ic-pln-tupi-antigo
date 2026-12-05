# Arquitetura · Fase 2

[Guia da fase](README.md) · [Contratos de dados](dados-e-proveniencia.md)

A Fase 1 é independente: `tupi/` normaliza e audita o TSV de demonstração, sem conhecer as lições. A Fase 2 não distribui esse TSV como dicionário de referência. Python 3.12 prepara o conteúdo; módulos JavaScript nativos apresentam a experiência; o Node 24 dá suporte à execução, checagem e build sem instalar dependências npm. O contrato JSON versionado é a fronteira entre as duas partes.

```text
Fonte autorizada + manifesto
              │
              ▼
Importação conservadora → auditoria → triagem humana
                                           │
                                itens e licenças revisados
                                           │
                                           ▼
Fixture sintética ──────────────────→ exportador JSON
                                           │
                              pacote demo ou oficial
                                           │
                                           ▼
             validação no app → motor → interface web
                                           │
                               progresso local versionado
```

- **Curadoria:** arquivos canônicos e contratos estão em [conteúdo](../../conteudo/ensino/README.md). Dados licenciados e aprovados podem entrar no pacote oficial; fixtures nunca são convertidas em corpus histórico. Material privado permanece fora do Git.
- **Motor:** regras de escolha e ordenação não dependem do layout. A resposta é uma lista de IDs, não uma comparação visual; itens repetidos precisam de IDs distintos. Valide a interação antes de corrigir; o mesmo envio só pode ser contado uma vez. O histórico necessário para retomar não equivale a telemetria.
- **Interface:** carrega conteúdo pelo caminho-base do app, separa navegação, exercício, fonte e conclusão. A falha de carregamento não vira uma lição vazia apresentada como normal. Em atualização do conteúdo, o app só aproveita progresso compatível com a versão esperada.
- **Dados locais:** não persista textos livres ou identidade. Uma falha de armazenamento não deve impedir o jogo; a redefinição só remove dados do próprio app. Sem backend e sem credenciais.
- **Build:** dependências fixadas em arquivos de configuração e travas; o bundle deve funcionar no caminho prefixado de uma hospedagem estática. Não presume acesso ou configuração de Pages.

**Próximo passo técnico, se necessário:** avaliar SQLite local para revisão quando o volume exigir consultas e transações. A versão publicável deve continuar exportável, auditável e independente de um banco remoto.
