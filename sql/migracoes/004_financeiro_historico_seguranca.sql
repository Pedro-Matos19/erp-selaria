-- 004: financeiro com categorias e lançamentos avulsos, fluxo de caixa,
--      histórico de eventos imutável, localização de estoque e RLS.
-- Idempotente: pode ser executada mais de uma vez.

BEGIN;

-- Estoque: onde o produto fica guardado
ALTER TABLE produtos ADD COLUMN IF NOT EXISTS localizacao TEXT;

-- Financeiro: categoria (base das análises de receita/despesa) e autor do lançamento
ALTER TABLE contas_pagar   ADD COLUMN IF NOT EXISTS categoria TEXT NOT NULL DEFAULT 'Outras despesas';
ALTER TABLE contas_receber ADD COLUMN IF NOT EXISTS categoria TEXT NOT NULL DEFAULT 'Outras receitas';
ALTER TABLE contas_pagar   ADD COLUMN IF NOT EXISTS usuario_email TEXT;
ALTER TABLE contas_receber ADD COLUMN IF NOT EXISTS usuario_email TEXT;

UPDATE contas_pagar SET categoria = 'Compra de mercadoria' WHERE compra_id IS NOT NULL;
UPDATE contas_receber SET categoria = 'Venda'   WHERE venda_id IS NOT NULL;
UPDATE contas_receber SET categoria = 'Serviço' WHERE ordem_id IS NOT NULL;

DO $$ BEGIN
    ALTER TABLE contas_pagar ADD CONSTRAINT contas_pagar_categoria_check CHECK (categoria IN (
        'Compra de mercadoria', 'Aluguel', 'Energia e água', 'Salários', 'Impostos',
        'Manutenção', 'Frete', 'Marketing', 'Outras despesas'
    ));
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    ALTER TABLE contas_receber ADD CONSTRAINT contas_receber_categoria_check CHECK (categoria IN (
        'Venda', 'Serviço', 'Rendimentos', 'Outras receitas'
    ));
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- Lançamento automático: a categoria acompanha o documento de origem
DO $$ BEGIN
    ALTER TABLE contas_pagar ADD CONSTRAINT contas_pagar_origem_check CHECK (
        (compra_id IS NULL) = (categoria <> 'Compra de mercadoria')
    );
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    ALTER TABLE contas_receber ADD CONSTRAINT contas_receber_origem_check CHECK (
        NOT (venda_id IS NOT NULL AND ordem_id IS NOT NULL)
        AND (venda_id IS NULL) = (categoria <> 'Venda')
        AND (ordem_id IS NULL) = (categoria <> 'Serviço')
    );
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

-- No máximo uma conta por documento de origem
CREATE UNIQUE INDEX IF NOT EXISTS contas_pagar_compra_unica
    ON contas_pagar (compra_id) WHERE compra_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS contas_receber_venda_unica
    ON contas_receber (venda_id) WHERE venda_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS contas_receber_ordem_unica
    ON contas_receber (ordem_id) WHERE ordem_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_cp_pagamento ON contas_pagar(data_pagamento);
CREATE INDEX IF NOT EXISTS idx_cr_recebimento ON contas_receber(data_recebimento);

-- Histórico de eventos: cada mudança de estado, quem fez e quando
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
CREATE INDEX IF NOT EXISTS idx_hist_entidade ON historico_eventos(entidade, entidade_id);
CREATE INDEX IF NOT EXISTS idx_hist_created ON historico_eventos(created_at);

-- Registros de histórico não podem ser alterados nem apagados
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

-- Fluxo de caixa realizado: tudo o que entrou e saiu de fato, com data e categoria
CREATE OR REPLACE VIEW vw_fluxo_caixa WITH (security_invoker = on) AS
SELECT cr.data_recebimento AS data,
       'Entrada'::TEXT     AS tipo,
       cr.categoria,
       cr.valor,
       cr.descricao,
       'conta_receber'::TEXT AS origem,
       cr.id               AS conta_id
FROM contas_receber cr
WHERE cr.status = 'Pago'
UNION ALL
SELECT cp.data_pagamento,
       'Saida'::TEXT,
       cp.categoria,
       cp.valor,
       cp.descricao,
       'conta_pagar'::TEXT,
       cp.id
FROM contas_pagar cp
WHERE cp.status = 'Pago';

-- RLS: o app conecta como dono das tabelas (ignora RLS); a API pública do
-- Supabase (chave anon) fica sem acesso, já que não há políticas.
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

COMMIT;
