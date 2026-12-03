BEGIN;

DO $$
DECLARE
    r RECORD;
BEGIN
    FOR r IN
        SELECT * FROM (VALUES
            ('status_compra', 'rascunho', 'Rascunho'),
            ('status_compra', 'confirmada', 'Confirmada'),
            ('status_compra', 'cancelada', 'Cancelada'),
            ('status_venda', 'rascunho', 'Rascunho'),
            ('status_venda', 'confirmada', 'Confirmada'),
            ('status_venda', 'cancelada', 'Cancelada'),
            ('status_os', 'aberta', 'Aberta'),
            ('status_os', 'em_andamento', 'Em_andamento'),
            ('status_os', 'finalizada', 'Finalizada'),
            ('status_os', 'cancelada', 'Cancelada'),
            ('tipo_servico', 'ajuste', 'Ajuste'),
            ('tipo_servico', 'conserto', 'Conserto'),
            ('tipo_servico', 'reforma', 'Reforma'),
            ('tipo_servico', 'outro', 'Outro'),
            ('tipo_movimentacao', 'entrada', 'Entrada'),
            ('tipo_movimentacao', 'saida', 'Saida'),
            ('origem_movimentacao', 'compra', 'Compra'),
            ('origem_movimentacao', 'venda', 'Venda'),
            ('origem_movimentacao', 'ordem_servico', 'Ordem_servico'),
            ('origem_movimentacao', 'ajuste_manual', 'Ajuste_manual'),
            ('status_financeiro', 'aberto', 'Aberto'),
            ('status_financeiro', 'pago', 'Pago'),
            ('status_financeiro', 'cancelado', 'Cancelado')
        ) AS v(tipo, antigo, novo)
    LOOP
        IF EXISTS (
            SELECT 1 FROM pg_enum e JOIN pg_type t ON t.oid = e.enumtypid
            WHERE t.typname = r.tipo AND e.enumlabel = r.antigo
        ) THEN
            EXECUTE format('ALTER TYPE %I RENAME VALUE %L TO %L', r.tipo, r.antigo, r.novo);
        END IF;
    END LOOP;
END $$;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_enum e JOIN pg_type t ON t.oid = e.enumtypid
        WHERE t.typname = 'categoria_produto' AND e.enumlabel = 'sela'
    ) THEN
        ALTER TABLE produtos ALTER COLUMN categoria TYPE TEXT;
        DROP TYPE categoria_produto;
        CREATE TYPE categoria_produto AS ENUM (
            'Espora', 'Sela', 'Conjunto', 'Forro', 'Ferragem', 'Loro', 'Luva', 'Cabecada'
        );
        UPDATE produtos SET categoria = CASE categoria
            WHEN 'sela' THEN 'Sela'
            WHEN 'freio' THEN 'Ferragem'
            WHEN 'estribo' THEN 'Ferragem'
            WHEN 'cabecada' THEN 'Cabecada'
            WHEN 'manta' THEN 'Forro'
            WHEN 'acessorio' THEN 'Espora'
            WHEN 'peca_reparo' THEN 'Ferragem'
            ELSE categoria
        END;
        ALTER TABLE produtos
            ALTER COLUMN categoria TYPE categoria_produto USING categoria::categoria_produto;
    END IF;
END $$;

ALTER TABLE clientes
    ADD COLUMN IF NOT EXISTS cep TEXT,
    ADD COLUMN IF NOT EXISTS logradouro TEXT,
    ADD COLUMN IF NOT EXISTS numero TEXT,
    ADD COLUMN IF NOT EXISTS complemento TEXT,
    ADD COLUMN IF NOT EXISTS bairro TEXT,
    ADD COLUMN IF NOT EXISTS cidade TEXT,
    ADD COLUMN IF NOT EXISTS estado CHAR(2) CHECK (estado IS NULL OR estado ~ '^[A-Z]{2}$');

ALTER TABLE fornecedores
    ADD COLUMN IF NOT EXISTS cep TEXT,
    ADD COLUMN IF NOT EXISTS logradouro TEXT,
    ADD COLUMN IF NOT EXISTS numero TEXT,
    ADD COLUMN IF NOT EXISTS complemento TEXT,
    ADD COLUMN IF NOT EXISTS bairro TEXT,
    ADD COLUMN IF NOT EXISTS cidade TEXT,
    ADD COLUMN IF NOT EXISTS estado CHAR(2) CHECK (estado IS NULL OR estado ~ '^[A-Z]{2}$');

DO $$
DECLARE
    tabela TEXT;
BEGIN
    FOREACH tabela IN ARRAY ARRAY['clientes', 'fornecedores'] LOOP
        IF EXISTS (
            SELECT 1 FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = tabela AND column_name = 'endereco'
        ) THEN
            EXECUTE format($q$
                UPDATE %I
                SET cidade = trim(substring(endereco FROM '^(.*\S)\s*-\s*[A-Za-z]{2}\s*$')),
                    estado = upper(substring(endereco FROM '-\s*([A-Za-z]{2})\s*$'))
                WHERE endereco ~ '^.*\S\s*-\s*[A-Za-z]{2}\s*$'
            $q$, tabela);
            EXECUTE format($q$
                UPDATE %I SET logradouro = endereco
                WHERE endereco IS NOT NULL AND cidade IS NULL AND logradouro IS NULL
            $q$, tabela);
            EXECUTE format('ALTER TABLE %I DROP COLUMN endereco', tabela);
        END IF;
    END LOOP;
END $$;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'produtos' AND column_name = 'preco_venda'
    ) THEN
        ALTER TABLE produtos RENAME COLUMN preco_venda TO preco_revenda;
        ALTER TABLE produtos RENAME CONSTRAINT produtos_preco_venda_check TO produtos_preco_revenda_check;
    END IF;
END $$;

ALTER TABLE produtos
    ADD COLUMN IF NOT EXISTS preco_atacado NUMERIC(12,2) NOT NULL DEFAULT 0
        CHECK (preco_atacado >= 0);

UPDATE produtos SET preco_atacado = preco_revenda WHERE preco_atacado = 0;

DO $$ BEGIN
    CREATE TYPE tipo_venda AS ENUM ('Atacado', 'Revenda');
EXCEPTION WHEN duplicate_object THEN NULL;
END $$;

ALTER TABLE vendas
    ADD COLUMN IF NOT EXISTS tipo_venda tipo_venda NOT NULL DEFAULT 'Revenda';

ALTER TABLE produtos ADD COLUMN IF NOT EXISTS foto_path TEXT;

INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES ('product_imgs', 'product_imgs', TRUE, 5242880, ARRAY['image/webp', 'image/jpeg', 'image/png'])
ON CONFLICT (id) DO UPDATE SET
    public = EXCLUDED.public,
    file_size_limit = EXCLUDED.file_size_limit,
    allowed_mime_types = EXCLUDED.allowed_mime_types;

COMMIT;
