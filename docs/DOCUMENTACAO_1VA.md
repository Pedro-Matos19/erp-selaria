# Documentação Técnica — 1ª VA

**Sistema:** Selaria Horizonte ERP  
**Disciplina:** Sistemas de Informação e Tecnologias  
**Instituição:** UFAPE — Bacharelado em Ciência da Computação  
**Período:** 2026.2  

---

## 1. Descrição do sistema

### 1.1 Contextualização

A **Selaria Horizonte** é uma loja de selaria e arreios para cavalo. Suas atividades incluem:

- compra de produtos e insumos junto a fornecedores;
- venda de selas, freios, estribos, cabeçadas, mantas e acessórios;
- serviços de **ajuste, conserto e reforma** de equipamentos equestres.

O ERP modela esse fluxo em módulos integrados, de modo que cada operação comercial ou operacional atualize estoque e financeiro de forma consistente.

### 1.2 Objetivo

Desenvolver um ERP simplificado que:

1. represente o fluxo operacional da selaria (cadastro → compra/venda/OS → estoque → financeiro);
2. persista dados em PostgreSQL (Supabase) com histórico auditável;
3. autentique usuários via Google (OIDC Streamlit);
4. gere base estruturada e temporal para a camada analítica da **2ª VA**.

### 1.3 Escopo

| Incluído (1ª VA) | Fora do escopo |
|---|---|
| Cadastro, Compras, Vendas, Estoque, Operacional, Financeiro | Dashboard BI / KPIs (2ª VA) |
| Autenticação Google + modo desenvolvimento local | App mobile nativo |
| CRUD + operações transacionais multi-módulo | NF-e / integração fiscal |
| Seed com histórico para análise temporal | Multi-empresa / filiais |

---

## 2. Descrição dos módulos

| Módulo | Papel | Integrações |
|---|---|---|
| **Cadastro** | Mantém clientes, fornecedores e produtos (categorias: sela, freio, estribo, cabeçada, manta, acessório, peça de reparo) | Base para todos os demais |
| **Compras** | Aquisições em ciclo `rascunho → confirmada \| cancelada` | Entrada de estoque + contas a pagar |
| **Vendas** | Vendas em ciclo `rascunho → confirmada \| cancelada` | Saída de estoque + contas a receber |
| **Estoque** | Saldos, histórico imutável e ajustes manuais | Recebe movimentos de compras, vendas, OS e ajuste |
| **Operacional** | Ordens de serviço (`aberta → em_andamento → finalizada \| cancelada`) | Consome peças + gera conta a receber |
| **Financeiro** | Contas a pagar/receber (`aberto → pago \| cancelado`) e consolidação | Recebe lançamentos automáticos das operações |
| **Autenticação** | Login Google (OIDC) + rastreio por e-mail; fallback local sem `[auth]` | Presente em todas as operações (`usuario_email`) |

### Status dos documentos

| Documento | Status possíveis |
|---|---|
| Compra / Venda | `rascunho`, `confirmada`, `cancelada` |
| Ordem de serviço | `aberta`, `em_andamento`, `finalizada`, `cancelada` |
| Conta a pagar/receber | `aberto`, `pago`, `cancelado` |

---

## 3. Modelo de dados (MER)

```mermaid
erDiagram
    CLIENTES ||--o{ VENDAS : realiza
    CLIENTES ||--o{ ORDENS_SERVICO : solicita
    CLIENTES ||--o{ CONTAS_RECEBER : deve
    FORNECEDORES ||--o{ COMPRAS : fornece
    FORNECEDORES ||--o{ CONTAS_PAGAR : cobra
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
    USUARIOS ||--o{ VENDAS : registra
    USUARIOS ||--o{ ORDENS_SERVICO : registra
```

### Principais entidades

| Entidade | Função |
|---|---|
| `clientes`, `fornecedores`, `produtos` | Cadastros mestres (soft-delete via `ativo`) |
| `compras` / `compra_itens` | Aquisições e itens |
| `vendas` / `venda_itens` | Vendas e itens |
| `ordens_servico` / `ordem_servico_itens` | Serviços e peças consumidas |
| `estoque_movimentacoes` | Histórico imutável (entrada/saída; origem: compra, venda, OS, ajuste) |
| `contas_pagar`, `contas_receber` | Impactos financeiros vinculados aos documentos |
| `usuarios` | Espelho do login Google (`email`, `google_sub`) |

**Scripts:** [`sql/schema.sql`](../sql/schema.sql) (DDL) e [`sql/seed.sql`](../sql/seed.sql) (clientes, fornecedores, produtos e documentos históricos).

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

| Operação | Efeitos na mesma transação |
|---|---|
| **Confirmar compra** | Atualiza `estoque_atual`, grava `estoque_movimentacoes` (entrada), atualiza `preco_custo` dos produtos e cria `contas_pagar` (vencimento padrão: +30 dias) |
| **Confirmar venda** | Valida saldo (`FOR UPDATE`), baixa estoque, grava movimentação (saída) e cria `contas_receber` (+15 dias) |
| **Finalizar OS** | Consome peças do estoque, consolida mão de obra + peças e cria `contas_receber` (+10 dias) |

Operações críticas usam **uma única transação** PostgreSQL com bloqueio `FOR UPDATE` no saldo do produto, evitando inconsistências concorrentes.

Cancelamento de compra/venda só é permitido em **rascunho** (sem efeito em estoque ou financeiro).

---

## 5. Regras de negócio

| Regra | Justificativa |
|---|---|
| Venda/OS só com cliente e produto cadastrados e ativos | Integridade referencial e rastreabilidade |
| Não permite estoque negativo na saída | Evita venda/consumo sem disponibilidade física |
| Compra/venda confirmadas não voltam a rascunho | Preserva histórico para análise |
| Cancelamento só em rascunho (compra/venda) | Documentos confirmados já impactaram estoque/financeiro |
| Movimentações de estoque nunca são sobrescritas | Temporalidade exigida para 2ª VA |
| Inativação (`ativo = false`) em vez de exclusão física | Mantém vínculos com documentos passados |
| OS finalizada gera receita (mão de obra + peças) | Serviço é fonte de receita da selaria |
| Confirmação de compra atualiza `preco_custo` | Reflete o último custo de aquisição |
| Timestamps (`created_at` / `updated_at`) nas entidades | Auditoria e análise temporal |
| Operações registram `usuario_email` | Rastreio de quem executou cada ação |

---

## 6. Arquitetura

```
erp-selaria/
  app.py                 # Entrada Streamlit: navegação e shell da aplicação
  ui/                    # Camada de apresentação
    paginas/             # Uma tela por módulo
    componentes.py       # Componentes visuais compartilhados
  services/              # Regras de negócio e orquestração multi-módulo
  db/                    # Acesso a dados (psycopg2 + connection pool simples)
  sql/                   # Schema (DDL), seed e migracoes/
  docs/                  # Documentação da 1ª VA
  .streamlit/            # Tema e exemplo de secrets
```

**Separação de responsabilidades**

- `ui/` — formulários e listagens Streamlit; sem SQL de negócio.
- `services/` — validações, confirmações e integrações entre estoque e financeiro.
- `db/` — conexão PostgreSQL/Supabase e helpers de query.

**Stack:** Python · Streamlit · PostgreSQL (Supabase) · Auth Google (OIDC Streamlit) · Streamlit Community Cloud · GitHub.

---

## 7. Como executar o fluxo completo (demonstração)

Pré-requisito: banco criado com `schema.sql` + `seed.sql` e app rodando (`streamlit run app.py`). Ver [README.md](../README.md).

1. **Cadastro** — conferir clientes, fornecedores e produtos do seed (ou cadastrar novos).
2. **Compras** — criar compra em rascunho → **Confirmar** → estoque sobe e aparece conta a pagar.
3. **Vendas** — criar venda em rascunho → **Confirmar** → estoque desce e aparece conta a receber.
4. **Operacional** — abrir OS com peças → **Finalizar** → peças consumidas e nova conta a receber.
5. **Estoque** — verificar saldos e histórico de movimentações (compra, venda, OS).
6. **Financeiro** — quitar/receber contas e observar o resumo consolidado do período.

Esse percurso evidencia a integração entre módulos e deixa trilha temporal pronta para a 2ª VA.
