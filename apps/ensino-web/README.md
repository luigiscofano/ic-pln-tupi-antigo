# Ensino web · Tupi Antigo

Aplicação piloto da **Fase 2** da IC. O pacote distribuído nesta prévia contém uma lição de seis exercícios sintéticos em português. Ele testa a interface e a trilha de fontes, sem apresentar esses exercícios como conteúdo histórico ou aula oficial de tupi antigo.

[Visão geral da Fase 2](../../docs/ensino/BASELINE.md) · [Preparação do conteúdo](../../conteudo/ensino/README.md) · [Pesquisa original](../../README.md)

## Rodar a prévia

Com Node.js 22 ou 24 e npm disponíveis, a partir da raiz do repositório:

```sh
cd apps/ensino-web
npm ci
npm run dev
```

Abra <http://127.0.0.1:4173/>. Em outra porta: `npm run dev -- --port 4174`. Para acesso na rede local, adicione `--host 0.0.0.0` apenas se a rede e os dispositivos forem de confiança. Não exponha o servidor de desenvolvimento à internet.

Na tela inicial, siga **Começar → Abrir lição → Iniciar lição**. Selecione uma opção ou componha a ordem com os cartões. A posição de cada cartão pode ser alterada pelas setas, sem arrastar. Em **Ver fonte**, examine a origem associada. Após **Verificar**, avance ou volte à questão; o aplicativo retoma o exercício ativo após recarregar, não salva a seleção de cartões e guarda apenas contadores agregados, versão e posição. Se o armazenamento estiver indisponível, a lição continua na sessão. Para limpar os dados deste app: **Lições → Gerenciar progresso local → Redefinir progresso**.

## Verificar e empacotar

```sh
npm run lint
npm test
npm run build
npm run preview
```

O build verifica o pacote antes de copiar a interface e os ativos para `dist/`. Para uma publicação autorizada, entregue o conteúdo de `dist/` num servidor estático. Os caminhos de ativos são relativos e a navegação usa fragmentos: o mesmo build pode ser servido em subdiretório sem reescrever rotas. A prévia não publica nada por conta própria. Não abra `index.html` diretamente como `file://`, pois os módulos e o carregamento de JSON usam HTTP.

## Como se organiza

| Caminho | Responsabilidade |
| --- | --- |
| `src/app.mjs` | Navegação, vistas, ações, foco e acessibilidade |
| `src/motor.mjs` | Seleção, ordenação, correção e repetição, sem DOM |
| `src/conteudo.mjs` | Validação do contrato que chega ao navegador |
| `src/progresso.mjs` | Armazenamento local versionado e limpeza seletiva |
| `src/estilo.css` | Paleta, componentes, layout responsivo e movimento reduzido |
| `public/conteudo.json` | Pacote gerado pelo pipeline Python, nunca editado manualmente |
| `test/` | Testes unitários usando o executor nativo do Node |

Esta edição usa módulos JavaScript nativos e contratos JSDoc, sem React, Vite ou dependências npm: no ambiente da implementação a instalação de pacotes externos não estava disponível, e o piloto não precisa de framework para cumprir seu fluxo. Não há backend, login, telemetria, cache offline especializado, áudio ou correção por IA. Um pacote incompatível mostra mensagem de erro em vez de abrir uma lição parcialmente.

Para trocar o conteúdo, siga o [README de curadoria](../../conteudo/ensino/README.md); não altere o JSON gerado para simular aprovação. Problemas de grafia, proveniência ou revisão devem ser corrigidos na origem.
