-- CPF/CNPJ único por tabela (clientes e fornecedores), comparando só letras e dígitos.
-- A aplicação já checa duplicidade; o índice garante isso também com dois cadastros simultâneos.
-- Se já houver duplicados, a migração para e lista quais são, sem alterar nada.
BEGIN;

DO $$
DECLARE
    dup TEXT;
BEGIN
    SELECT string_agg(t || ': ' || chave, ', ') INTO dup FROM (
        SELECT 'clientes' AS t, regexp_replace(upper(documento), '[^0-9A-Z]', '', 'g') AS chave
        FROM clientes WHERE documento IS NOT NULL
        GROUP BY 2 HAVING count(*) > 1 AND regexp_replace(upper(min(documento)), '[^0-9A-Z]', '', 'g') <> ''
        UNION ALL
        SELECT 'fornecedores', regexp_replace(upper(documento), '[^0-9A-Z]', '', 'g')
        FROM fornecedores WHERE documento IS NOT NULL
        GROUP BY 2 HAVING count(*) > 1 AND regexp_replace(upper(min(documento)), '[^0-9A-Z]', '', 'g') <> ''
    ) d;
    IF dup IS NOT NULL THEN
        RAISE EXCEPTION 'Documentos duplicados, corrija antes de migrar: %', dup;
    END IF;
END $$;

CREATE UNIQUE INDEX IF NOT EXISTS clientes_documento_unico
    ON clientes ((regexp_replace(upper(documento), '[^0-9A-Z]', '', 'g')))
    WHERE documento IS NOT NULL AND regexp_replace(upper(documento), '[^0-9A-Z]', '', 'g') <> '';

CREATE UNIQUE INDEX IF NOT EXISTS fornecedores_documento_unico
    ON fornecedores ((regexp_replace(upper(documento), '[^0-9A-Z]', '', 'g')))
    WHERE documento IS NOT NULL AND regexp_replace(upper(documento), '[^0-9A-Z]', '', 'g') <> '';

COMMIT;
