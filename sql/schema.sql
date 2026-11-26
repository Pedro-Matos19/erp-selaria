-- ERP Selaria Horizonte - Schema PostgreSQL (1ª VA)
-- Execute no SQL Editor do Supabase

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ENUMs idempotentes (CREATE TYPE não aceita IF NOT EXISTS em versões comuns do PG)
DO $$ BEGIN
    CREATE TYPE categoria_produto AS ENUM (
        'sela', 'freio', 'estribo', 'cabecada', 'manta', 'acessorio', 'peca_reparo'
    );
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE status_compra AS ENUM ('rascunho', 'confirmada', 'cancelada');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE status_venda AS ENUM ('rascunho', 'confirmada', 'cancelada');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE status_os AS ENUM ('aberta', 'em_andamento', 'finalizada', 'cancelada');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE tipo_servico AS ENUM ('ajuste', 'conserto', 'reforma', 'outro');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE tipo_movimentacao AS ENUM ('entrada', 'saida');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE origem_movimentacao AS ENUM ('compra', 'venda', 'ordem_servico', 'ajuste_manual');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE status_financeiro AS ENUM ('aberto', 'pago', 'cancelado');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- ===================== CADASTROS =====================

CREATE TABLE IF NOT EXISTS usuarios (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email           TEXT NOT NULL UNIQUE,
    nome            TEXT,
    google_sub      TEXT UNIQUE,
    ativo           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS clientes (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nome            TEXT NOT NULL,
    documento       TEXT,
    telefone        TEXT,
    email           TEXT,
    endereco        TEXT,
    ativo           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS fornecedores (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nome            TEXT NOT NULL,
    documento       TEXT,
    telefone        TEXT,
    email           TEXT,
    endereco        TEXT,
    ativo           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS produtos (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nome            TEXT NOT NULL,
    categoria       categoria_produto NOT NULL,
    descricao       TEXT,
    unidade         TEXT NOT NULL DEFAULT 'UN',
    preco_custo     NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (preco_custo >= 0),
    preco_venda     NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (preco_venda >= 0),
    estoque_atual   NUMERIC(12,3) NOT NULL DEFAULT 0 CHECK (estoque_atual >= 0),
    estoque_minimo  NUMERIC(12,3) NOT NULL DEFAULT 0 CHECK (estoque_minimo >= 0),
    ativo           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ===================== COMPRAS =====================

CREATE TABLE IF NOT EXISTS compras (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fornecedor_id   UUID NOT NULL REFERENCES fornecedores(id),
    numero          TEXT NOT NULL UNIQUE,
    status          status_compra NOT NULL DEFAULT 'rascunho',
    data_compra     DATE NOT NULL DEFAULT CURRENT_DATE,
    valor_total     NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (valor_total >= 0),
    observacoes     TEXT,
    usuario_email   TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS compra_itens (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    compra_id       UUID NOT NULL REFERENCES compras(id) ON DELETE CASCADE,
    produto_id      UUID NOT NULL REFERENCES produtos(id),
    quantidade      NUMERIC(12,3) NOT NULL CHECK (quantidade > 0),
    preco_unitario  NUMERIC(12,2) NOT NULL CHECK (preco_unitario >= 0),
    subtotal        NUMERIC(12,2) NOT NULL CHECK (subtotal >= 0),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ===================== VENDAS =====================

CREATE TABLE IF NOT EXISTS vendas (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cliente_id      UUID NOT NULL REFERENCES clientes(id),
    numero          TEXT NOT NULL UNIQUE,
    status          status_venda NOT NULL DEFAULT 'rascunho',
    data_venda      DATE NOT NULL DEFAULT CURRENT_DATE,
    valor_total     NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (valor_total >= 0),
    observacoes     TEXT,
    usuario_email   TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS venda_itens (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    venda_id        UUID NOT NULL REFERENCES vendas(id) ON DELETE CASCADE,
    produto_id      UUID NOT NULL REFERENCES produtos(id),
    quantidade      NUMERIC(12,3) NOT NULL CHECK (quantidade > 0),
    preco_unitario  NUMERIC(12,2) NOT NULL CHECK (preco_unitario >= 0),
    subtotal        NUMERIC(12,2) NOT NULL CHECK (subtotal >= 0),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ===================== OPERACIONAL (OS) =====================

CREATE TABLE IF NOT EXISTS ordens_servico (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cliente_id      UUID NOT NULL REFERENCES clientes(id),
    numero          TEXT NOT NULL UNIQUE,
    tipo_servico    tipo_servico NOT NULL DEFAULT 'ajuste',
    descricao       TEXT NOT NULL,
    status          status_os NOT NULL DEFAULT 'aberta',
    data_abertura   DATE NOT NULL DEFAULT CURRENT_DATE,
    data_finalizacao DATE,
    valor_mao_obra  NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (valor_mao_obra >= 0),
    valor_pecas     NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (valor_pecas >= 0),
    valor_total     NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (valor_total >= 0),
    observacoes     TEXT,
    usuario_email   TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (data_finalizacao IS NULL OR data_finalizacao >= data_abertura)
);

CREATE TABLE IF NOT EXISTS ordem_servico_itens (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ordem_id        UUID NOT NULL REFERENCES ordens_servico(id) ON DELETE CASCADE,
    produto_id      UUID NOT NULL REFERENCES produtos(id),
    quantidade      NUMERIC(12,3) NOT NULL CHECK (quantidade > 0),
    preco_unitario  NUMERIC(12,2) NOT NULL CHECK (preco_unitario >= 0),
    subtotal        NUMERIC(12,2) NOT NULL CHECK (subtotal >= 0),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ===================== ESTOQUE =====================

CREATE TABLE IF NOT EXISTS estoque_movimentacoes (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    produto_id      UUID NOT NULL REFERENCES produtos(id),
    tipo            tipo_movimentacao NOT NULL,
    origem          origem_movimentacao NOT NULL,
    origem_id       UUID,
    quantidade      NUMERIC(12,3) NOT NULL CHECK (quantidade > 0),
    saldo_apos      NUMERIC(12,3) NOT NULL CHECK (saldo_apos >= 0),
    observacao      TEXT,
    usuario_email   TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ===================== FINANCEIRO =====================

CREATE TABLE IF NOT EXISTS contas_pagar (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fornecedor_id   UUID REFERENCES fornecedores(id),
    compra_id       UUID REFERENCES compras(id),
    descricao       TEXT NOT NULL,
    valor           NUMERIC(12,2) NOT NULL CHECK (valor >= 0),
    vencimento      DATE NOT NULL,
    status          status_financeiro NOT NULL DEFAULT 'aberto',
    data_pagamento  DATE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (
        (status = 'pago' AND data_pagamento IS NOT NULL)
        OR (status <> 'pago')
    )
);

CREATE TABLE IF NOT EXISTS contas_receber (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cliente_id      UUID REFERENCES clientes(id),
    venda_id        UUID REFERENCES vendas(id),
    ordem_id        UUID REFERENCES ordens_servico(id),
    descricao       TEXT NOT NULL,
    valor           NUMERIC(12,2) NOT NULL CHECK (valor >= 0),
    vencimento      DATE NOT NULL,
    status          status_financeiro NOT NULL DEFAULT 'aberto',
    data_recebimento DATE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (
        (status = 'pago' AND data_recebimento IS NOT NULL)
        OR (status <> 'pago')
    )
);

-- ===================== ÍNDICES =====================

CREATE INDEX IF NOT EXISTS idx_compras_fornecedor ON compras(fornecedor_id);
CREATE INDEX IF NOT EXISTS idx_compras_data ON compras(data_compra);
CREATE INDEX IF NOT EXISTS idx_compra_itens_compra ON compra_itens(compra_id);
CREATE INDEX IF NOT EXISTS idx_compra_itens_produto ON compra_itens(produto_id);

CREATE INDEX IF NOT EXISTS idx_vendas_cliente ON vendas(cliente_id);
CREATE INDEX IF NOT EXISTS idx_vendas_data ON vendas(data_venda);
CREATE INDEX IF NOT EXISTS idx_venda_itens_venda ON venda_itens(venda_id);
CREATE INDEX IF NOT EXISTS idx_venda_itens_produto ON venda_itens(produto_id);

CREATE INDEX IF NOT EXISTS idx_os_cliente ON ordens_servico(cliente_id);
CREATE INDEX IF NOT EXISTS idx_os_data ON ordens_servico(data_abertura);
CREATE INDEX IF NOT EXISTS idx_os_itens_ordem ON ordem_servico_itens(ordem_id);
CREATE INDEX IF NOT EXISTS idx_os_itens_produto ON ordem_servico_itens(produto_id);

CREATE INDEX IF NOT EXISTS idx_estoque_mov_produto ON estoque_movimentacoes(produto_id);
CREATE INDEX IF NOT EXISTS idx_estoque_mov_created ON estoque_movimentacoes(created_at);
CREATE INDEX IF NOT EXISTS idx_estoque_mov_origem ON estoque_movimentacoes(origem, origem_id);

CREATE INDEX IF NOT EXISTS idx_cp_venc ON contas_pagar(vencimento);
CREATE INDEX IF NOT EXISTS idx_cp_fornecedor ON contas_pagar(fornecedor_id);
CREATE INDEX IF NOT EXISTS idx_cp_compra ON contas_pagar(compra_id);
CREATE INDEX IF NOT EXISTS idx_cr_venc ON contas_receber(vencimento);
CREATE INDEX IF NOT EXISTS idx_cr_cliente ON contas_receber(cliente_id);
CREATE INDEX IF NOT EXISTS idx_cr_venda ON contas_receber(venda_id);
CREATE INDEX IF NOT EXISTS idx_cr_ordem ON contas_receber(ordem_id);
