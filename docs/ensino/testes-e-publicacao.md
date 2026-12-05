# Testes e publicação · Fase 2

[Guia da fase](README.md) · [Fase 1: validação original](../VALIDACAO.md)

## Linha de base

[Inventário e evidências iniciais](BASELINE.md).

Commit da branch padrão no início: `9e2d8590d5c6a0f7ad8337103cd6525b6fab6ca8`. Doze testes da Fase 1 passaram; a demonstração exportou três registros sintéticos, dois sinalizados, com `linguistic_validation: false`. O teste do núcleo do Colab com planilha sintética também passou. O executor de notebook em kernel novo não concluiu no ambiente local por restrições a sockets ZeroMQ. Essa execução não valida o acervo.

## Matriz de aceitação

| Camada | Cenários | Evidência esperada |
| --- | --- | --- |
| Fase 1 | unittest e processamento da demo | Comando, contagens e saída de auditoria; não alterar legado |
| Dados | IDs duplicados, chaves órfãs, homógrafos, caracteres Unicode, campos vazios e contrato inválido | Testes em `tests/ensino`; validar, auditar e exportar duas vezes com resultados idênticos |
| Publicação | Candidato, direitos pendentes, versão alterada ou revisão ausente | Construção oficial bloqueada com erro claro |
| Motor | Correção, opções duplicadas, token repetido por ID, tentativa estável, envio duplo e retomada | Testes unitários do app |
| Navegador | Iniciar, selecionar, ordenar, feedback, fontes, concluir, repetir, recarregar e retomar | Testes ponta a ponta e prévias reais; anotar dimensões usadas |
| Interface e acessibilidade | 320–1440 px, zoom 200%, teclado, movimento reduzido, leitor de tela, rede lenta | Revisão manual e checks automatizados; listar separadamente o que não foi medido |
| CI | Checks existentes e novos | Sem mudanças nos direitos de execução ou no deployment; resultados remotos só após execução real |

Para os comandos atuais, ver [app](../../apps/ensino-web/README.md) e [dados](../../conteudo/ensino/README.md). Separe evidências locais de CI remota. Rode em cópia limpa; revise diff, links, licença de dependências e acessibilidade no nível permitido pela rodada. Não registre status como concluído sem a evidência correspondente.

## Evidência local da prévia

- **Dados:** 17 testes Python. **Motor/interface:** 10 testes JavaScript.
- **Chrome 151:** sete testes passaram, cobrindo fluxo completo em computador, larguras 320/390/768 px com recarga, teclado, persistência do menu e do foco, movimento reduzido, recuperação de falha com latência simulada, limpeza seletiva do progresso e verificação automatizada com axe-core 4.14.1 (exercício corrigido e fonte visível em 390 e 1440 px; zero violações detectadas nessa amostra). [Capturas reais](README.md#prévia-visual) em 390 px e 1440 px.
- **Não medido nesta rodada:** teste manual com leitor de tela, zoom real de 200%, aprendizagem com participantes e execução remota do workflow. A lista de aceite acima descreve também as verificações que ainda precisam ser feitas, não uma certificação de acessibilidade.

## Preparação dos PRs

1. Estrutura de fases e documentação de baseline.
2. Pipeline, regras de revisão, contratos, fontes autorizadas e fixtures.
3. App, interações e testes do motor.
4. Evidências, CI de Fase 2, testes de navegador e materiais de apresentação.

No PR informe dependência, o que mudou, como foi verificado e quais dados são sintéticos. Atualize o README afetado no mesmo PR do módulo. PRs locais ou patches não significam abertura, merge ou release; esses atos dependem de autorização e regras do repositório. Não fazer push direto em main, alterar Pages ou anexar corpus bruto. Antes de publicar, reproduza em instalação limpa, confirme caminho-base e verifique o pacote oficial e seus créditos separadamente da demonstração.

### Reproduzir o teste em navegador

Após gerar o pacote e rodar `npm run build` no app, execute na raiz:

```sh
python -m pip install -r tests/ensino_browser/requirements.txt
python -m playwright install chromium
python -m unittest discover -s tests/ensino_browser -v
```

O teste de auditoria automatizada é opcional. Para rodá-lo, aponte a variável de ambiente `AXE_JS` para o arquivo `axe.min.js` da versão 4.14.1, obtido da distribuição oficial de [axe-core](https://github.com/dequelabs/axe-core) e conferido contra o hash de integridade dessa distribuição. Não requer que o app baixe ou carregue o auditor em produção. `CHROMIUM_PATH` pode ser usado para indicar localmente um executável Chromium compatível.
