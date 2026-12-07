# Relatório de Chamados GLPI

Script em Python puro (somente biblioteca padrão) que lê um **CSV de chamados
exportado do GLPI** e gera um relatório com os indicadores mais úteis para a
rotina de um suporte técnico N1: volume de chamados, distribuição por status,
prioridade e categoria, abertos x encerrados, tempo médio de solução e a lista
de chamados críticos que ainda estão abertos.

## O que ele gera

- **Total de chamados**, **abertos** e **encerrados**
- Contagem **por status** (Novo, Em atendimento, Pendente, Solucionado, Fechado…)
- Contagem **por prioridade** e **por categoria**
- **Tempo médio de solução** (para chamados com data de abertura e de solução)
- **⚠ Lista de chamados críticos/urgentes abertos** (prioridade *Muito alta*,
  *Urgente* ou *Crítica* e ainda não encerrados) — a lista que o suporte
  precisa olhar primeiro
- Saída em **texto no console** e em **arquivo Markdown** (`relatorio.md`)

## Requisitos

- Python 3.8 ou superior
- Nenhuma biblioteca externa

## Como exportar o CSV do GLPI

1. No GLPI, abra **Assistência → Chamados**
2. Use a busca/filtros para selecionar o período e os chamados desejados
3. Clique no botão de **exportação** (ícone de exportar acima da lista) e
   escolha o formato **CSV**
4. Confira se as colunas exportadas incluem: `ID`, `Título`, `Status`,
   `Prioridade`, `Categoria`, `Solicitante`, `Técnico`, `Data de abertura` e
   `Data de solução`

> O script detecta automaticamente se o separador do CSV é `;` (padrão comum
> nas exportações em português) ou `,` e aceita datas nos formatos
> `AAAA-MM-DD HH:MM:SS` e `DD/MM/AAAA HH:MM`.

## Como rodar

```bash
# Com o CSV de exemplo incluso (dados 100% fictícios)
python3 relatorio_chamados.py chamados_exemplo.csv

# Com uma exportação real do GLPI
python3 relatorio_chamados.py meus_chamados.csv

# Escolhendo o nome do arquivo Markdown de saída
python3 relatorio_chamados.py meus_chamados.csv --saida relatorio_novembro.md
```

Tratamento de erros: se o arquivo não existir, estiver vazio ou sem chamados,
o script avisa o que aconteceu e encerra sem gerar relatório quebrado. Se
alguma coluna esperada estiver faltando, ele avisa e segue com o que houver.

## Exemplo de saída (console)

```
=================================================================
RELATÓRIO DE CHAMADOS — GLPI
Arquivo analisado: chamados_exemplo.csv
=================================================================

Total de chamados: 18
Chamados abertos:   8
Chamados encerrados: 10
Tempo médio de solução: 8.9 h (~0.4 dia(s), base: 10 chamado(s) com solução)

Chamados por status:
  - Fechado: 6
  - Solucionado: 4
  - Em atendimento (atribuído): 3
  ...

Chamados críticos/urgentes ABERTOS:
  ⚠ #102 [Muito alta] Sistema de regulação médica muito lento — Status: Em atendimento (atribuído) | Aberto em: 2026-11-28 09:05:00
  ⚠ #108 [Muito alta] Painel de senhas do pronto atendimento travado — Status: Em atendimento (atribuído) | Aberto em: 2026-11-29 07:15:00
  ...
```

Além do console, é gerado o arquivo `relatorio.md` com o mesmo conteúdo em
tabelas Markdown — pronto para colar em um relatório, e-mail ou documentação
da equipe. Um exemplo gerado a partir do CSV fictício está em
`relatorio_exemplo.md`.

## Sobre os dados de exemplo

O arquivo `chamados_exemplo.csv` contém **18 chamados 100% fictícios**, criados
apenas para demonstração, retratando situações típicas de suporte N1 em um
ambiente de saúde (impressoras, sistema de regulação, prontuário eletrônico,
rede, telefonia etc.). Nenhum dado real de pessoa ou empresa é usado.

## Estrutura do projeto

```
relatorio-chamados-glpi/
├── relatorio_chamados.py   # Código principal
├── chamados_exemplo.csv    # CSV fictício de exemplo (18 chamados)
├── relatorio_exemplo.md    # Relatório gerado a partir do exemplo
└── README.md
```

## Melhorias futuras

- [ ] Filtrar o relatório por período (mês/semana) via linha de comando
- [ ] Ranking de categorias com mais chamados e de técnicos por volume
- [ ] Alerta de chamados abertos há mais de X dias (SLA estourado)
- [ ] Gerar também uma versão HTML do relatório
- [ ] Ler os chamados direto da API REST do GLPI, sem precisar exportar o CSV
- [ ] Gráficos simples (barras em texto ou imagem) a partir dos indicadores

## Autor

Rafaell Korpalski — estudante de Engenharia da Computação e estagiário de
Suporte Técnico N1, usuário de GLPI e Zabbix, com foco em Infraestrutura e NOC.
