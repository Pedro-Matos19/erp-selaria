# Documentação Técnica — 1ª VA

**Sistema:** Selaria Horizonte ERP  
**Disciplina:** Sistemas de Informação e Tecnologias  
**Instituição:** UFAPE — Bacharelado em Ciência da Computação  
**Período:** 2026.2  
**Aplicação publicada:** https://erp-selaria.streamlit.app

---

## 1. Descrição do sistema

### 1.1 Contextualização

A **Selaria Horizonte** é uma loja de selaria e arreios para cavalo no Agreste pernambucano. Ela atende dois públicos:

- **varejo (revenda ao consumidor):** vaqueiros e cavaleiros que compram no balcão;
- **atacado:** haras, parques de vaquejada e outras selarias que revendem os produtos.

Além da venda de selas, esporas, ferragens, cabeçadas, forros e acessórios, a loja mantém uma **oficina** que faz ajustes, consertos e reformas de equipamentos. A demanda é sazonal: cresce na temporada de vaquejadas (agosto a janeiro) e em dezembro.

### 1.2 Objetivo

Desenvolver um ERP simplificado que:

1. represente o fluxo operacional da selaria (cadastro → compra / orçamento e venda / ordem de serviço → estoque → financeiro);
2. persista os dados em PostgreSQL (Supabase) com histórico imutável e temporal;
3. autentique usuários com Google e restrinja o acesso a contas autorizadas;
4. gere uma base estruturada e volumosa para a camada analítica da **2ª VA**.

### 1.3 Escopo

| Incluído (1ª VA) | Fora do escopo |
|---|---|
| Cadastro, Compras, Vendas, Estoque, Operacional, Financeiro | Dashboard BI / KPIs (2ª VA) |
| Login Google + lista de acesso + rastreio de usuário | Perfis de permissão por módulo |
| Orçamento → venda, comprovantes de venda e de OS | NF-e / integração fiscal |
| Fluxo de caixa, despesas e receitas avulsas | Conciliação bancária automática |
| Histórico de eventos imutável e gerador de 12 meses de dados | Multi-empresa / filiais |

---

## 2. Descrição dos módulos

| Módulo | Papel | Integrações |
|---|---|---|
| **Cadastro** | Clientes, fornecedores e produtos (categorias: Espora, Sela, Conjunto, Forro, Ferragem, Loro, Luva, Cabeçada). Foto do produto no Supabase Storage (`foto_path`). Valida CPF/CNPJ, telefone, e-mail e CEP; documento único. Remoção por inativação. | Base de todos os demais |
| **Compras** | Pedido ao fornecedor (`Rascunho`) confirmado na chegada da mercadoria | Entrada no estoque, atualização do custo, conta a pagar |
| **Vendas** | Orçamento (`Rascunho`) → venda `Confirmada` ou `Cancelada`; preço por tabela de atacado ou revenda; comprovante | Saída do estoque, conta a receber |
| **Estoque** | Saldos, localização física, estoque mínimo, histórico imutável de movimentações e ajuste de inventário com motivo | Recebe movimentos de compras, vendas, OS e ajustes |
| **Operacional** | Ordens de serviço da oficina (`Aberta → Em andamento → Finalizada`, ou `Cancelada`) com mão de obra e peças; comprovante | Consumo de peças no estoque, conta a receber |
| **Financeiro** | Contas a pagar e a receber por categoria, baixa com data, despesas e receitas avulsas, contas vencidas, **fluxo de caixa** realizado e previsto | Recebe os lançamentos automáticos das operações |
| **Autenticação** | Login Google (OIDC), lista de e-mails e domínios liberados, bloqueio de usuário inativo | Todas as operações gravam o e-mail do usuário |

### Status dos documentos

| Documento | Status possíveis |
|---|---|
| Compra | `Rascunho`, `Confirmada`, `Cancelada` |
| Venda | `Rascunho` (exibido como **Orçamento**), `Confirmada`, `Cancelada` |
| Ordem de serviço | `Aberta`, `Em_andamento`, `Finalizada`, `Cancelada` |
| Conta a pagar / receber | `Aberto`, `Pago`, `Cancelado` |

---

## 3. Modelo de dados (MER)

```mermaid
erDiagram
    CLIENTES ||--o{ VENDAS : realiza
    CLIENTES ||--o{ ORDENS_SERVICO : solicita
    CLIENTES |o--o{ CONTAS_RECEBER : deve
    FORNECEDORES ||--o{ COMPRAS : fornece
    FORNECEDORES |o--o{ CONTAS_PAGAR : cobra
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

    CLIENTES {
        uuid id PK
        text nome
        text documento UK "CPF/CNPJ normalizado"
        text telefone
        text cidade
        char estado
        bool ativo
        timestamptz created_at
    }
    FORNECEDORES {
        uuid id PK
        text nome
        text documento UK
        bool ativo
    }
    PRODUTOS {
        uuid id PK
        text nome
        enum categoria
        text foto_path "arquivo no Storage"
        text localizacao
        numeric preco_custo
        numeric preco_atacado
        numeric preco_revenda
        numeric estoque_atual "nunca negativo"
        numeric estoque_minimo
        bool ativo
    }
    COMPRAS {
        uuid id PK
        uuid fornecedor_id FK
        text numero UK "CP-AAAA-NNN"
        enum status
        date data_compra
        numeric valor_total
        text usuario_email
        timestamptz created_at
    }
    VENDAS {
        uuid id PK
        uuid cliente_id FK
        text numero UK "VD-AAAA-NNN"
        enum tipo_venda "Atacado | Revenda"
        enum status
        date data_venda
        numeric valor_total
        text usuario_email
    }
    ORDENS_SERVICO {
        uuid id PK
        uuid cliente_id FK
        text numero UK "OS-AAAA-NNN"
        enum tipo_servico
        enum status
        date data_abertura
        date data_finalizacao
        numeric valor_mao_obra
        numeric valor_pecas
        numeric valor_total
    }
    ESTOQUE_MOVIMENTACOES {
        uuid id PK
        uuid produto_id FK
        enum tipo "Entrada | Saida"
        enum origem "Compra | Venda | Ordem_servico | Ajuste_manual"
        uuid origem_id
        numeric quantidade
        numeric saldo_apos
        text usuario_email
        timestamptz created_at
    }
    CONTAS_PAGAR {
        uuid id PK
        uuid fornecedor_id FK
        uuid compra_id FK "único"
        text categoria
        numeric valor
        date vencimento
        enum status
        date data_pagamento
    }
    CONTAS_RECEBER {
        uuid id PK
        uuid cliente_id FK
        uuid venda_id FK "único"
        uuid ordem_id FK "único"
        text categoria
        numeric valor
        date vencimento
        enum status
        date data_recebimento
    }
    HISTORICO_EVENTOS {
        uuid id PK
        text entidade
        uuid entidade_id
        text acao
        text status_anterior
        text status_novo
        jsonb detalhes
        text usuario_email
        timestamptz created_at
    }
    USUARIOS {
        uuid id PK
        text email UK
        text nome
        text google_sub UK
        bool ativo
    }
```

Os itens (`compra_itens`, `venda_itens`, `ordem_servico_itens`) guardam produto, quantidade, preço unitário e subtotal. `historico_eventos` referencia compras, vendas, OS e contas de forma polimórfica (`entidade` + `entidade_id`). `usuarios` se liga às operações pelo e-mail gravado em `usuario_email`.

### Principais entidades

| Entidade | Função |
|---|---|
| `clientes`, `fornecedores`, `produtos` | Cadastros mestres (inativação via `ativo`). O produto guarda localização e `foto_path` |
| `compras` / `compra_itens` | Pedidos de compra e itens |
| `vendas` / `venda_itens` | Orçamentos e vendas, com itens |
| `ordens_servico` / `ordem_servico_itens` | Serviços da oficina e peças consumidas |
| `estoque_movimentacoes` | Histórico imutável de entradas e saídas, com saldo após cada movimento |
| `contas_pagar`, `contas_receber` | Obrigações e direitos financeiros, por categoria |
| `historico_eventos` | Linha do tempo imutável de cada documento: ação, status de/para, detalhes, usuário |
| `usuarios` | Contas Google que já entraram no sistema |
| `vw_fluxo_caixa` (view) | Todas as entradas e saídas realizadas, com data e categoria |

**Scripts:** [`sql/schema.sql`](../sql/schema.sql) (estrutura completa), [`sql/seed.sql`](../sql/seed.sql) (cadastros), [`sql/migracoes/`](../sql/migracoes) (alterações incrementais) e [`scripts/gerar_historico.py`](../scripts/gerar_historico.py) (histórico operacional).

---

## 4. Integração entre módulos

### 4.1 Fluxo de dados

```mermaid
flowchart LR
  Cadastro --> Compras
  Cadastro --> Vendas
  Cadastro --> Operacional
  Compras -->|entrada + custo| Estoque
  Compras -->|conta a pagar| Financeiro
  Vendas -->|saída| Estoque
  Vendas -->|conta a receber| Financeiro
  Operacional -->|consumo de peças| Estoque
  Operacional -->|receita de serviço| Financeiro
  Financeiro -->|fluxo de caixa| BI[(2ª VA)]
  Estoque --> BI
```

### 4.2 Operações que envolvem mais de um módulo

Todas rodam numa **única transação** PostgreSQL. Se uma etapa falha, nada é gravado.

| Operação | Efeitos |
|---|---|
| **Confirmar compra** | Trava e soma o saldo de cada produto, grava as movimentações de entrada, atualiza `preco_custo`, cria a conta a pagar (`Compra de mercadoria`, vencimento +30 dias) e registra os eventos |
| **Confirmar venda** | Trava o saldo (`SELECT … FOR UPDATE`), recusa se faltar estoque, grava as saídas, cria a conta a receber (`Venda`, +15 dias) e registra os eventos |
| **Finalizar OS** | Consome as peças do estoque, soma mão de obra e peças, cria a conta a receber (`Serviço`, +10 dias) e registra os eventos |
| **Baixar conta** | Grava a data efetiva do pagamento ou recebimento, que passa a compor o fluxo de caixa; o histórico guarda os dias de atraso |
| **Ajustar estoque** | Edita o produto e lança a diferença como movimentação `Ajuste_manual` com motivo, na mesma transação |

Compras e vendas só podem ser canceladas em rascunho, ou seja, antes de afetar estoque e financeiro. Uma conta cancelada exige motivo, que fica no histórico.

---

## 5. Regras de negócio

| Regra | Justificativa |
|---|---|
| Venda, compra e OS só com cliente/fornecedor e produtos ativos | Integridade referencial e rastreabilidade |
| Estoque nunca fica negativo (CHECK no banco + validação na saída) | Não se vende nem se consome o que não existe fisicamente |
| Documento confirmado não volta a rascunho; só rascunho pode ser editado ou cancelado | Preserva o que já impactou estoque e financeiro |
| Movimentações de estoque e eventos não podem ser alterados nem apagados (trigger) | Exigência de histórico sem sobrescrita (item 9.3) |
| No máximo uma conta por compra, venda ou OS (índice único) | Evita cobrança ou pagamento em dobro |
| As categorias `Compra de mercadoria`, `Venda` e `Serviço` só nascem dos documentos de origem (CHECK) | Uma despesa de mercadoria sem entrada no estoque deixaria os módulos incoerentes |
| O valor de conta vinculada a um documento não pode ser editado; vencimento e descrição podem | O valor segue o documento de origem |
| Baixa não aceita data futura; cancelamento de conta exige motivo | Coerência temporal e auditoria |
| Venda de atacado usa a tabela de preço de atacado. Na tela, a conta a receber da venda vence em 15 dias, no atacado e na revenda | Preço de revenda para o balcão e preço de atacado para quem revende. O prazo da tela é o mesmo nos dois casos |
| Confirmar compra atualiza `preco_custo` | Reflete o último custo de aquisição (base de margem na 2ª VA) |
| CPF/CNPJ válido e único por cadastro | Evita clientes e fornecedores duplicados |
| Inativação em vez de exclusão física | Mantém o vínculo com documentos passados |
| Toda operação grava `usuario_email` e timestamps | Rastreabilidade e análise temporal |

---

## 6. Autenticação, controle de acesso e segurança

- **Login Google (OIDC)** com `st.login`. A sessão identifica o usuário pelo e-mail.
- **Lista de acesso** em `[acesso].emails` nos secrets: e-mails específicos ou domínios inteiros (ex.: `@ufape.edu.br`). Qualquer outra conta é recusada.
- **Usuário inativo** (`usuarios.ativo = false`) é bloqueado, mesmo que esteja na lista.
- **Falha fechada:** sem a configuração de login, o app não abre. O modo sem login (`MODO_DESENVOLVIMENTO`) existe só para rodar localmente.
- **Banco:** RLS ligado em todas as tabelas e sem políticas, então a API pública do Supabase não lê nem escreve nada. O app conecta direto como dono das tabelas. Segredos ficam fora do Git (`.streamlit/secrets.toml` no `.gitignore`).

---

## 7. Dados para a 2ª VA

- `scripts/gerar_historico.py` simula 12 meses de operação com as regras do ERP: compras semanais de reposição, vendas de varejo e atacado com sazonalidade de vaquejada, ordens de serviço, despesas fixas (aluguel, folha, energia, impostos sobre o faturamento, frete, manutenção, marketing) e baixas com atraso, que é maior entre os revendedores. Nesse histórico, a conta da venda de atacado vence em 30 dias e a de revenda em 15. Na tela, as duas vencem em 15 dias.
- Resultado no banco: cerca de 700 vendas, 140 OS, 120 compras, 1.400 movimentações de estoque, 1.100 contas e 4.200 eventos, sem nenhuma divergência entre saldo e histórico.
- Toda tabela operacional tem data de negócio (`data_venda`, `vencimento`, `data_pagamento`…) e `created_at`, o que permite agregar por dia, semana ou mês. A view `vw_fluxo_caixa` já consolida o realizado.

---

## 8. Arquitetura

```
erp-selaria/
  app.py                 # Entrada Streamlit: login, navegação e shell
  ui/                    # Camada de apresentação (sem SQL)
    paginas/             # Uma tela por módulo
    componentes.py       # Tabelas, cartões, histórico do documento, diálogos
    auth.py              # Login Google e lista de acesso
  services/              # Regras de negócio e transações entre módulos
    compras.py, vendas.py, operacional.py, estoque.py, financeiro.py, cadastro.py
    auditoria.py         # Histórico de eventos
    comprovante.py       # Comprovantes de venda e OS
    storage.py           # Fotos de produto no Supabase Storage
  db/connection.py       # Conexão psycopg2 por operação (commit/rollback)
  sql/                   # schema.sql, seed.sql, reset.sql, migracoes/
  scripts/               # Gerador de histórico, keep-alive, envio de fotos
  docs/                  # Esta documentação
```

**Separação de responsabilidades:** a `ui/` só coleta dados e exibe resultados. Os `services/` validam, decidem e executam as transações que atravessam módulos. O `db/` abre a conexão, faz commit e faz rollback em caso de erro. Com isso, a mesma regra vale tanto para a tela quanto para o gerador de dados e para os testes.

**Stack:** Python · Streamlit · PostgreSQL (Supabase) · Google OIDC · Streamlit Community Cloud · GitHub.

---

## 9. Demonstração do fluxo completo

1. **Cadastro:** cadastrar um cliente (CPF validado) e um produto com localização.
2. **Compras:** criar o pedido e confirmar. O estoque sobe e surge a conta a pagar. O histórico do documento mostra quem criou e quem confirmou.
3. **Vendas:** criar o orçamento e confirmar a venda. O estoque desce, surge a conta a receber e fica disponível o **comprovante**.
4. **Operacional:** abrir a OS com peças, iniciar e finalizar. As peças saem do estoque, a receita do serviço entra no financeiro e o comprovante é gerado.
5. **Estoque:** conferir os saldos, os itens abaixo do mínimo e o histórico de movimentações por produto.
6. **Financeiro:** registrar o recebimento com data, lançar uma despesa avulsa (ex.: aluguel) e ver o **fluxo de caixa** por mês e por categoria.
