# Design e acessibilidade · Fase 2

[Linhas da pesquisa](BASELINE.md) · [Executar o piloto](../../apps/ensino-web/README.md)

A direção visual é uma **identidade editorial marcada pelo til**, com azul-tinta, coral, superfície clara e tipografia em destaque. O símbolo é abstrato, não um grafismo tradicional. Cabeçalho, rodapé e ritmo de leitura persistem ao navegar. A tela inicial prioriza o início da lição, e a tela de exercício prioriza enunciado, resposta e feedback. Não copie mascotes, marcas ou grafismos de terceiros nem atribua formas abstratas a povos indígenas. Em material cultural específico, registre autoria, contexto e autorização apropriada.

| Papel | Referência |
| --- | --- |
| Papel e superfície | `#F9F8F5` · `#FFFFFF` |
| Tinta e ação principal | `#132239` · `#203E65` |
| Coral escuro e nota de fonte | `#9D3828` · `#194C82` |
| Sucesso, atenção e erro | `#286047` · `#785314` · `#9B3434` |

Esses são tokens de direção, não uma declaração de contraste. A referência normativa é [WCAG 2.2 AA](https://www.w3.org/TR/WCAG22/). Verifique texto normal a 4,5:1, texto grande a 3:1 e controles/estados relevantes a 3:1 nas superfícies reais. Use rótulo e ícone além de cor. Valide visualmente `ã`, `î`, `ɨ`, `β`, `ʔ` e `ŋ` e confirme que copiar o texto conserva seus caracteres.

- **Grade:** uma coluna em telas estreitas, leitura limitada em telas largas, ritmo de 4/8/12/16/24/32 px, corpo perto de 16 px ou maior e alvo de toque em torno de 44 px. Testar 320, 390, 768 e 1440 px e zoom a 200%.
- **Movimento:** feedback de pressão/seleção em 120–180 ms; mudanças de página ou etapa em 145 ms. Usar opacidade ou deslocamento curto sem mudar a posição do alvo. Com movimento reduzido, manter os estados perceptíveis sem precisar da animação. Não há áudio automático.
- **Semântica:** foco visível e ordenado, rótulos explícitos, regiões de feedback e navegação previsível. O foco muda para o próximo enunciado depois de avançar, não enquanto o usuário escolhe. Confira teclado e leitor de tela manualmente; checagem automática sozinha não certifica conformidade.
- **Layout:** em mobile, não esconder ações atrás de rodapés fixos nem forçar rolagem horizontal. Fontes e detalhes devem ser consultáveis sem perder a escolha atual.
