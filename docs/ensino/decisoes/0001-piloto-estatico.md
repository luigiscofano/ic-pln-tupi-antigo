# ADR 0001 · Piloto estático, auditável e sem conta

**Estado:** decisão de engenharia da prévia, não decisão linguística institucional.

**Contexto:** o objetivo é provar o caminho de uma fonte até um exercício, sem distribuir material não revisado. A Fase 1 já usa Python e separa demonstração de produção. O ambiente local de implementação não acessou o registro npm.

**Decisão:** usar Python para preparo e auditoria; JSON versionado e validado como interface; módulos JavaScript nativos no app; armazenamento local de progresso; build sem dependências npm instaladas. Não usar banco remoto, conta, telemetria ou IA para correção. O plano de React/TypeScript/Vite fica como alternativa futura, não como dependência escondida.

**Consequências:** reprodução e hospedagem estática simples; a interface pode ser entregue e verificada sem baixar dependências npm. O contrato precisa de guardas em tempo de execução e testes entre Python e app. Componentes e motor devem permanecer pequenos para evitar acoplamento. Limpeza de dados do navegador apaga o progresso local; não há sincronização.

**Gatilho para revisitar:** várias unidades reais, colaboração que exija um editor, estado de UI difícil de testar ou benefício concreto de tipos e componentes de framework. Preserve contrato, acessibilidade e histórico ao revisitar.
