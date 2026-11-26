# Documentação Técnica — 1ª VA

**Sistema:** Selaria Horizonte ERP  
**Disciplina:** Sistemas de Informação e Tecnologias  
**Instituição:** UFAPE — Bacharelado em Ciência da Computação  
**Período:** 2026.2  

---

## 1. Descrição do sistema

### 1.1 Contextualização

A **Selaria Horizonte** é uma loja de selaria e arreios para cavalo. Suas atividades incluem compra de produtos e insumos junto a fornecedores, venda de selas, freios, estribos, cabeçadas, mantas e acessórios, além de serviços de **ajuste, conserto e reforma** de equipamentos equestres.

### 1.2 Objetivo

Desenvolver um ERP simplificado que represente o fluxo operacional da empresa, com módulos integrados, persistência em PostgreSQL (Supabase), autenticação Google e geração de dados estruturados para a camada analítica (2ª VA).

### 1.3 Escopo

| Incluído (1ª VA) | Fora do escopo |
|---|---|
| Cadastro, Compras, Vendas, Estoque, Operacional, Financeiro | Dashboard BI / KPIs |
| Autenticação Google | App mobile nativo |
| CRUD + operações transacionais integradas | NF-e / integração fiscal |

---

## 2. Descrição dos módulos

| Módulo | Papel | Integrações |
|---|---|---|
| **Cadastro** | Mantém clientes, fornecedores e produtos | Base para todos os demais |
| **Compras** | Registra aquisições (rascunho → confirmação) | Entrada de estoque + contas a pagar |
| **Vendas** | Registra vendas comerciais | Saída de estoque + contas a receber |
| **Estoque** | Saldos, histórico e ajustes manuais | Recebe movimentos de compras, vendas e OS |
| **Operacional** | Ordens de serviço (ajuste/conserto) | Consome peças + gera conta a receber |
| **Financeiro** | Contas a pagar/receber e consolidação | Recebe lançamentos automáticos |
| **Autenticação** | Login Google + rastreio por e-mail | Presente em todas as operações |

---

## 3. Modelo de dados (MER)

```mermaid
erDiagram
    CLIENTES ||--o{ VENDAS : realiza
    CLIENTES ||--o{ ORDENS_SERVICO : solicita
    FORNECEDORES ||--o{ COMPRAS : fornece
    PRODUTOS ||--o{ COMPRA_ITENS : compoe
    PRODUTOS ||--o{ VENDA_ITENS : compoe
    PRODUTOS ||--o{ ORDEM_SERVICO_ITENS : consome
    PRODUTOS ||--o{ ESTOQUE_MOVIMENTACOES : movimenta
    COMPRAS ||--|{ COMPRA_ITENS : possui
    COMPRAS ||--o| CONTAS_PAGAR : gera
    VENDAS ||--|{ VENDA_ITENS : possui
    VENDAS ||--o| CONTAS_RECEBER : gera
    ORDENS_SERVICO ||--o{ ORDEM_SERVICO_ITENS : possui
    ORDENS_SERVICO ||--o| CONTAS_RECEBER : gera
    USUARIOS ||--o{ COMPRAS : registra
```

### Principais entidades

- `clientes`, `fornecedores`, `produtos` — cadastros mestres (soft-delete via `ativo`)
- `compras` / `compra_itens` — aquisições
- `vendas` / `venda_itens` — vendas
- `ordens_servico` / `ordem_servico_itens` — operacional
- `estoque_movimentacoes` — histórico imutável de entradas/saídas
- `contas_pagar`, `contas_receber` — impactos financeiros
- `usuarios` — espelho do login Google

Scripts: [`sql/schema.sql`](../sql/schema.sql) e [`sql/seed.sql`](../sql/seed.sql).

---

## 4. Integração entre módulos

### 4.1 Fluxo de dados

```mermaid
flowchart LR
  Cadastro --> Compras
  Cadastro --> Vendas
  Cadastro --> Operacional
  Compras -->|entrada| Estoque
  Compras -->|conta_a_pagar| Financeiro
  Vendas -->|saida| Estoque
  Vendas -->|conta_a_receber| Financeiro
  Operacional -->|consumo_pecas| Estoque
  Operacional -->|receita_servico| Financeiro
```

### 4.2 Operações multi-módulo

1. **Confirmar compra:** atualiza `estoque_atual`, grava `estoque_movimentacoes` (entrada) e cria `contas_pagar`.
2. **Confirmar venda:** valida saldo, baixa estoque, grava movimentação (saída) e cria `contas_receber`.
3. **Finalizar OS:** consome peças do estoque e cria `contas_receber` com valor de mão de obra + peças.

Todas as operações críticas ocorrem na **mesma transação** PostgreSQL (`FOR UPDATE` no saldo do produto), evitando inconsistências.

---

## 5. Regras de negócio

| Regra | Justificativa |
|---|---|
| Venda/OS só com cliente e produto cadastrados | Integridade referencial e rastreabilidade |
| Não permite estoque negativo na saída | Evita venda sem disponibilidade física |
| Compra/venda confirmadas não voltam a rascunho | Preserva histórico para análise |
| Movimentações de estoque nunca são sobrescritas | Temporalidade exigida para 2ª VA |
| Inativação em vez de exclusão física nos cadastros | Mantém vínculos com documentos passados |
| OS finalizada gera receita financeira | Serviço é fonte de receita da selaria |
| Timestamps (`created_at`/`updated_at`) em entidades | Auditoria e análise temporal |

---

## 6. Arquitetura

```
erp-selaria/
  app.py                 # Interface / navegação Streamlit
  modules/               # Camada de apresentação (UI)
  services/              # Regras de negócio e integração
  db/                    # Acesso a dados (psycopg2)
  sql/                   # Schema e seed
  docs/                  # Documentação
```

**Separação de responsabilidades:** UI (`modules`) não contém SQL de negócio; `services` orquestra integrações; `db` isola a conexão PostgreSQL/Supabase.

**Stack:** Python, Streamlit, PostgreSQL (Supabase), autenticação Google (OIDC Streamlit), publicação no Streamlit Community Cloud, versionamento no GitHub.

---

## 7. Como executar o fluxo completo (demonstração)

1. Cadastrar (ou usar seed) cliente, fornecedor e produto  
2. Criar compra em rascunho → **Confirmar** → ver entrada no Estoque e conta a pagar no Financeiro  
3. Criar venda em rascunho → **Confirmar** → ver saída no Estoque e conta a receber  
4. Abrir OS com peças → **Finalizar** → ver consumo de peças e nova conta a receber  
5. No Financeiro, quitar/receber contas e observar o resumo consolidado  
