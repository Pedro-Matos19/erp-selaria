CREATE EXTENSION IF NOT EXISTS "pgcrypto";

DO $$ BEGIN
    CREATE TYPE categoria_produto AS ENUM (
        'Espora', 'Sela', 'Conjunto', 'Forro', 'Ferragem', 'Loro', 'Luva', 'Cabecada'
    );
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE status_compra AS ENUM ('Rascunho', 'Confirmada', 'Cancelada');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE status_venda AS ENUM ('Rascunho', 'Confirmada', 'Cancelada');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE tipo_venda AS ENUM ('Atacado', 'Revenda');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE status_os AS ENUM ('Aberta', 'Em_andamento', 'Finalizada', 'Cancelada');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE tipo_servico AS ENUM ('Ajuste', 'Conserto', 'Reforma', 'Outro');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE tipo_movimentacao AS ENUM ('Entrada', 'Saida');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE origem_movimentacao AS ENUM ('Compra', 'Venda', 'Ordem_servico', 'Ajuste_manual');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE status_financeiro AS ENUM ('Aberto', 'Pago', 'Cancelado');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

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
    cep             TEXT,
    logradouro      TEXT,
    numero          TEXT,
    complemento     TEXT,
    bairro          TEXT,
    cidade          TEXT,
    estado          CHAR(2) CHECK (estado IS NULL OR estado ~ '^[A-Z]{2}$'),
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
    cep             TEXT,
    logradouro      TEXT,
    numero          TEXT,
    complemento     TEXT,
    bairro          TEXT,
    cidade          TEXT,
    estado          CHAR(2) CHECK (estado IS NULL OR estado ~ '^[A-Z]{2}$'),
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
    localizacao     TEXT,
    foto_path       TEXT,
    preco_custo     NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (preco_custo >= 0),
    preco_atacado   NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (preco_atacado >= 0),
    preco_revenda   NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (preco_revenda >= 0),
    estoque_atual   NUMERIC(12,3) NOT NULL DEFAULT 0 CHECK (estoque_atual >= 0),
    estoque_minimo  NUMERIC(12,3) NOT NULL DEFAULT 0 CHECK (estoque_minimo >= 0),
    ativo           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS compras (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fornecedor_id   UUID NOT NULL REFERENCES fornecedores(id),
    numero          TEXT NOT NULL UNIQUE,
    status          status_compra NOT NULL DEFAULT 'Rascunho',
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

CREATE TABLE IF NOT EXISTS vendas (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cliente_id      UUID NOT NULL REFERENCES clientes(id),
    numero          TEXT NOT NULL UNIQUE,
    tipo_venda      tipo_venda NOT NULL DEFAULT 'Revenda',
    status          status_venda NOT NULL DEFAULT 'Rascunho',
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

CREATE TABLE IF NOT EXISTS ordens_servico (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cliente_id      UUID NOT NULL REFERENCES clientes(id),
    numero          TEXT NOT NULL UNIQUE,
    tipo_servico    tipo_servico NOT NULL DEFAULT 'Ajuste',
    descricao       TEXT NOT NULL,
    status          status_os NOT NULL DEFAULT 'Aberta',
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

CREATE TABLE IF NOT EXISTS contas_pagar (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fornecedor_id   UUID REFERENCES fornecedores(id),
    compra_id       UUID REFERENCES compras(id),
    descricao       TEXT NOT NULL,
    categoria       TEXT NOT NULL DEFAULT 'Outras despesas',
    valor           NUMERIC(12,2) NOT NULL CHECK (valor >= 0),
    vencimento      DATE NOT NULL,
    status          status_financeiro NOT NULL DEFAULT 'Aberto',
    data_pagamento  DATE,
    usuario_email   TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (
        (status = 'Pago' AND data_pagamento IS NOT NULL)
        OR (status <> 'Pago')
    ),
    CONSTRAINT contas_pagar_categoria_check CHECK (categoria IN (
        'Compra de mercadoria', 'Aluguel', 'Energia e água', 'Salários', 'Impostos',
        'Manutenção', 'Frete', 'Marketing', 'Outras despesas'
    )),
    -- Compra de mercadoria só nasce de uma compra confirmada (e vice-versa)
    CONSTRAINT contas_pagar_origem_check CHECK (
        (compra_id IS NULL) = (categoria <> 'Compra de mercadoria')
    )
);

CREATE TABLE IF NOT EXISTS contas_receber (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cliente_id      UUID REFERENCES clientes(id),
    venda_id        UUID REFERENCES vendas(id),
    ordem_id        UUID REFERENCES ordens_servico(id),
    descricao       TEXT NOT NULL,
    categoria       TEXT NOT NULL DEFAULT 'Outras receitas',
    valor           NUMERIC(12,2) NOT NULL CHECK (valor >= 0),
    vencimento      DATE NOT NULL,
    status          status_financeiro NOT NULL DEFAULT 'Aberto',
    data_recebimento DATE,
    usuario_email   TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (
        (status = 'Pago' AND data_recebimento IS NOT NULL)
        OR (status <> 'Pago')
    ),
    CONSTRAINT contas_receber_categoria_check CHECK (categoria IN (
        'Venda', 'Serviço', 'Rendimentos', 'Outras receitas'
    )),
    -- Venda e Serviço só nascem de venda confirmada / OS finalizada
    CONSTRAINT contas_receber_origem_check CHECK (
        NOT (venda_id IS NOT NULL AND ordem_id IS NOT NULL)
        AND (venda_id IS NULL) = (categoria <> 'Venda')
        AND (ordem_id IS NULL) = (categoria <> 'Serviço')
    )
);

-- Histórico de eventos: cada mudança de estado dos documentos, quem fez e quando
CREATE TABLE IF NOT EXISTS historico_eventos (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entidade        TEXT NOT NULL CHECK (entidade IN (
                        'compra', 'venda', 'ordem_servico', 'conta_pagar', 'conta_receber'
                    )),
    entidade_id     UUID NOT NULL,
    referencia      TEXT,
    acao            TEXT NOT NULL,
    status_anterior TEXT,
    status_novo     TEXT,
    detalhes        JSONB,
    usuario_email   TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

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
CREATE INDEX IF NOT EXISTS idx_cp_pagamento ON contas_pagar(data_pagamento);
CREATE INDEX IF NOT EXISTS idx_cr_recebimento ON contas_receber(data_recebimento);

-- No máximo uma conta por documento de origem
CREATE UNIQUE INDEX IF NOT EXISTS contas_pagar_compra_unica
    ON contas_pagar (compra_id) WHERE compra_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS contas_receber_venda_unica
    ON contas_receber (venda_id) WHERE venda_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS contas_receber_ordem_unica
    ON contas_receber (ordem_id) WHERE ordem_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_hist_entidade ON historico_eventos(entidade, entidade_id);
CREATE INDEX IF NOT EXISTS idx_hist_created ON historico_eventos(created_at);

-- CPF/CNPJ único (comparando só letras e dígitos). Ver migracoes/003_documento_unico.sql.
CREATE UNIQUE INDEX IF NOT EXISTS clientes_documento_unico
    ON clientes ((regexp_replace(upper(documento), '[^0-9A-Z]', '', 'g')))
    WHERE documento IS NOT NULL AND regexp_replace(upper(documento), '[^0-9A-Z]', '', 'g') <> '';
CREATE UNIQUE INDEX IF NOT EXISTS fornecedores_documento_unico
    ON fornecedores ((regexp_replace(upper(documento), '[^0-9A-Z]', '', 'g')))
    WHERE documento IS NOT NULL AND regexp_replace(upper(documento), '[^0-9A-Z]', '', 'g') <> '';

-- Histórico e movimentações de estoque não podem ser alterados nem apagados
CREATE OR REPLACE FUNCTION bloquear_alteracao_historico() RETURNS trigger
LANGUAGE plpgsql SET search_path = '' AS $$
BEGIN
    RAISE EXCEPTION 'Registros de % são imutáveis', TG_TABLE_NAME;
END $$;

DROP TRIGGER IF EXISTS historico_eventos_imutavel ON historico_eventos;
CREATE TRIGGER historico_eventos_imutavel
    BEFORE UPDATE OR DELETE ON historico_eventos
    FOR EACH ROW EXECUTE FUNCTION bloquear_alteracao_historico();

DROP TRIGGER IF EXISTS estoque_movimentacoes_imutavel ON estoque_movimentacoes;
CREATE TRIGGER estoque_movimentacoes_imutavel
    BEFORE UPDATE OR DELETE ON estoque_movimentacoes
    FOR EACH ROW EXECUTE FUNCTION bloquear_alteracao_historico();

-- Fluxo de caixa realizado (base do Financeiro e da 2ª VA)
CREATE OR REPLACE VIEW vw_fluxo_caixa WITH (security_invoker = on) AS
SELECT cr.data_recebimento AS data, 'Entrada'::TEXT AS tipo, cr.categoria, cr.valor,
       cr.descricao, 'conta_receber'::TEXT AS origem, cr.id AS conta_id
FROM contas_receber cr WHERE cr.status = 'Pago'
UNION ALL
SELECT cp.data_pagamento, 'Saida'::TEXT, cp.categoria, cp.valor,
       cp.descricao, 'conta_pagar'::TEXT, cp.id
FROM contas_pagar cp WHERE cp.status = 'Pago';

-- RLS sem políticas: a API pública do Supabase não acessa nada; o app conecta
-- como dono das tabelas (postgres) e não é afetado.
ALTER TABLE usuarios               ENABLE ROW LEVEL SECURITY;
ALTER TABLE clientes               ENABLE ROW LEVEL SECURITY;
ALTER TABLE fornecedores           ENABLE ROW LEVEL SECURITY;
ALTER TABLE produtos               ENABLE ROW LEVEL SECURITY;
ALTER TABLE compras                ENABLE ROW LEVEL SECURITY;
ALTER TABLE compra_itens           ENABLE ROW LEVEL SECURITY;
ALTER TABLE vendas                 ENABLE ROW LEVEL SECURITY;
ALTER TABLE venda_itens            ENABLE ROW LEVEL SECURITY;
ALTER TABLE ordens_servico         ENABLE ROW LEVEL SECURITY;
ALTER TABLE ordem_servico_itens    ENABLE ROW LEVEL SECURITY;
ALTER TABLE estoque_movimentacoes  ENABLE ROW LEVEL SECURITY;
ALTER TABLE contas_pagar           ENABLE ROW LEVEL SECURITY;
ALTER TABLE contas_receber         ENABLE ROW LEVEL SECURITY;
ALTER TABLE historico_eventos      ENABLE ROW LEVEL SECURITY;

INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES ('product_imgs', 'product_imgs', TRUE, 5242880, ARRAY['image/webp', 'image/jpeg', 'image/png'])
ON CONFLICT (id) DO UPDATE SET
    public = EXCLUDED.public,
    file_size_limit = EXCLUDED.file_size_limit,
    allowed_mime_types = EXCLUDED.allowed_mime_types;
