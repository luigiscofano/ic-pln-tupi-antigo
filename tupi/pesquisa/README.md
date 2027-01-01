# Pesquisa aplicada

[Execução completa](../../docs/pesquisa/README.md) ·
[Fundamentação e créditos](../../docs/pesquisa/referencias.md)

| Módulo | Responsabilidade |
| --- | --- |
| `fontes` | Reutilizar a auditoria da Fase 1 e importar a aba mapeada do XLSX |
| `paginas` | Ler as caixas do Poppler e propor inícios em ordem de leitura |
| `cotejo` | Localizar coincidências de lemas sem confirmar identidades |
| `painel` | Gerar HTML autônomo para classificar linhas e exportar decisões |
| `revisao` | Validar decisões, reconstruir fragmentos e medir CER e F1 |
| `curadoria` | Associar uma decisão humana a cada acepção usada |
| `lexico` | Recuperar alternativas e produzir tarefas pareadas |
| `experimento` | Ocultar a condição experimental e apurar as notas |
| `__main__` | Compor as etapas por linha de comando |

Não são feitas chamadas de rede. O arquivo HTML deve ficar junto ao módulo na
instalação do código. Depois de gerado, o painel pode ser aberto separadamente.
