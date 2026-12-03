INSERT INTO clientes (nome, documento, telefone, email, cidade, estado) VALUES
('João Cavalcante', '111.111.111-11', '87999001122', 'joao@email.com', 'Serra Talhada', 'PE'),
('Maria das Dores', '222.222.222-22', '87999003344', 'maria@email.com', 'Garanhuns', 'PE'),
('Pedro Arreiro', '333.333.333-33', '87999005566', 'pedro@email.com', 'Caruaru', 'PE'),
('Ana Maria', '444.444.444-44', '87999007788', 'ana@email.com', 'Petrolina', 'PE'),
('Carlos das Esporas', '555.555.555-55', '87999009900', 'carlos@email.com', 'Recife', 'PE'),
('Fernanda Cunha', '666.666.666-66', '87999112233', 'fernanda@email.com', 'Bom Conselho', 'PE'),
('Rafael Matos', '777.777.777-77', '87999114455', 'rafael@email.com', 'Salgueiro', 'PE'),
('Juliana Prado', '888.888.888-88', '87999116677', 'juliana@email.com', 'Arcoverde', 'PE');

INSERT INTO fornecedores (nome, documento, telefone, email, cidade, estado) VALUES
('Couro Nordeste LTDA', '12.345.678/0001-90', '8133331111', 'vendas@couronordeste.com', 'Recife', 'PE'),
('Metalurgica Cavalo Forte', '98.765.432/0001-10', '8133332222', 'contato@cavaloforte.com', 'Jaboatão', 'PE'),
('Arreios Sul Import', '11.222.333/0001-44', '5133333333', 'import@arreiosul.com', 'Porto Alegre', 'RS'),
('Fibras e Mantas PE', '22.333.444/0001-55', '8733334444', 'mantas@fibraspe.com', 'Garanhuns', 'PE');

INSERT INTO produtos (nome, foto_path, categoria, descricao, unidade, preco_custo, preco_atacado, preco_revenda, estoque_atual, estoque_minimo) VALUES
('Espora intermediária', 'seed/espora-intermediaria.webp', 'Espora', 'Espora intermediária', 'PAR', 100.00, 162.00, 180.00, 12, 3),
('Espora profissional', 'seed/espora-profissional.webp', 'Espora', 'Espora profissional', 'PAR', 130.00, 207.00, 230.00, 9, 3),
('Kit sela semiprofissional', 'seed/kit-sela-semiprofissional.webp', 'Sela', 'Kit sela semiprofissional', 'UN', 500.00, 810.00, 900.00, 4, 1),
('Selas intermediárias', 'seed/selas-intermediarias.webp', 'Sela', 'Sela intermediária', 'UN', 360.00, 585.00, 650.00, 5, 2),
('Selas de campo', 'seed/selas-de-campo.webp', 'Sela', 'Sela de campo', 'UN', 330.00, 540.00, 600.00, 6, 2),
('Selas premium', 'seed/selas-premium.webp', 'Sela', 'Sela premium', 'UN', 520.00, 855.00, 950.00, 3, 1),
('Sela profissional', 'seed/sela-profissional.webp', 'Sela', 'Sela profissional', 'UN', 470.00, 765.00, 850.00, 6, 2),
('Kit Sela Profissional', 'seed/kit-sela-profissional.webp', 'Sela', 'Kit sela profissional', 'UN', 720.00, 1170.00, 1300.00, 2, 1),
('Kit sela de campo', 'seed/kit-sela-de-campo.webp', 'Sela', 'Kit sela de campo', 'UN', 550.00, 900.00, 1000.00, 3, 1),
('Conjunto de lã', 'seed/conjunto-de-la.webp', 'Conjunto', 'Conjunto de lã', 'UN', 120.00, 198.00, 220.00, 8, 2),
('Conjunto Neoprene', 'seed/conjunto-neoprene.webp', 'Conjunto', 'Conjunto neoprene', 'UN', 120.00, 198.00, 220.00, 7, 2),
('Forro oval', 'seed/forro-oval.webp', 'Forro', 'Forro oval', 'UN', 125.00, 207.00, 230.00, 13, 4),
('Cortadeira', 'seed/cortadeira.webp', 'Ferragem', 'Cortadeira', 'UN', 70.00, 117.00, 130.00, 14, 4),
('Queixeira', 'seed/queixeira.webp', 'Ferragem', 'Queixeira', 'UN', 25.00, 45.00, 50.00, 38, 10),
('Bridão', 'seed/bridao.webp', 'Ferragem', 'Bridão', 'UN', 38.00, 63.00, 70.00, 25, 6),
('Breque / Professora', 'seed/breque-professora.webp', 'Ferragem', 'Breque / professora', 'UN', 80.00, 135.00, 150.00, 6, 2),
('Bridia', 'seed/bridia.webp', 'Ferragem', 'Bridia', 'UN', 65.00, 108.00, 120.00, 8, 2),
('Luva padrão', 'seed/luva-padrao.webp', 'Luva', 'Luva padrão', 'PAR', 80.00, 135.00, 150.00, 10, 3),
('Cabeçada', 'seed/cabecada.webp', 'Cabecada', 'Cabeçada', 'UN', 70.00, 117.00, 130.00, 16, 4);

DO $$
DECLARE
    f1 UUID; f2 UUID; f3 UUID;
    sela UUID; bridao UUID; cortadeira UUID; cabecada UUID; forro UUID; queixeira UUID;
    c_id UUID;
BEGIN
    SELECT id INTO f1 FROM fornecedores WHERE nome LIKE 'Couro Nordeste%' LIMIT 1;
    SELECT id INTO f2 FROM fornecedores WHERE nome LIKE 'Metalurgica%' LIMIT 1;
    SELECT id INTO f3 FROM fornecedores WHERE nome LIKE 'Arreios Sul%' LIMIT 1;

    SELECT id INTO sela FROM produtos WHERE nome = 'Sela profissional';
    SELECT id INTO bridao FROM produtos WHERE nome = 'Bridão';
    SELECT id INTO cortadeira FROM produtos WHERE nome = 'Cortadeira';
    SELECT id INTO cabecada FROM produtos WHERE nome = 'Cabeçada';
    SELECT id INTO forro FROM produtos WHERE nome = 'Forro oval';
    SELECT id INTO queixeira FROM produtos WHERE nome = 'Queixeira';

    IF f1 IS NULL OR sela IS NULL THEN
        RAISE EXCEPTION 'Seed: cadastros base não encontrados (rode após popular clientes/fornecedores/produtos)';
    END IF;

    INSERT INTO compras (fornecedor_id, numero, status, data_compra, valor_total, usuario_email)
    VALUES (f1, 'CP-2026-001', 'Confirmada', CURRENT_DATE - 90, 1410.00, 'seed@selaria.com')
    RETURNING id INTO c_id;
    INSERT INTO compra_itens (compra_id, produto_id, quantidade, preco_unitario, subtotal) VALUES
    (c_id, sela, 3, 470.00, 1410.00);
    INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email)
    VALUES (sela, 'Entrada', 'Compra', c_id, 3, 7, 'Entrada compra CP-2026-001', 'seed@selaria.com');
    INSERT INTO contas_pagar (fornecedor_id, compra_id, descricao, valor, vencimento, status, data_pagamento)
    VALUES (f1, c_id, 'Pagamento compra CP-2026-001', 1410.00, CURRENT_DATE - 60, 'Pago', CURRENT_DATE - 60);

    INSERT INTO compras (fornecedor_id, numero, status, data_compra, valor_total, usuario_email)
    VALUES (f2, 'CP-2026-002', 'Confirmada', CURRENT_DATE - 60, 1460.00, 'seed@selaria.com')
    RETURNING id INTO c_id;
    INSERT INTO compra_itens (compra_id, produto_id, quantidade, preco_unitario, subtotal) VALUES
    (c_id, bridao, 20, 38.00, 760.00),
    (c_id, cortadeira, 10, 70.00, 700.00);
    INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email) VALUES
    (bridao, 'Entrada', 'Compra', c_id, 20, 26, 'Entrada compra CP-2026-002', 'seed@selaria.com'),
    (cortadeira, 'Entrada', 'Compra', c_id, 10, 14, 'Entrada compra CP-2026-002', 'seed@selaria.com');
    INSERT INTO contas_pagar (fornecedor_id, compra_id, descricao, valor, vencimento, status)
    VALUES (f2, c_id, 'Pagamento compra CP-2026-002', 1460.00, CURRENT_DATE + 15, 'Aberto');

    INSERT INTO compras (fornecedor_id, numero, status, data_compra, valor_total, usuario_email)
    VALUES (f3, 'CP-2026-003', 'Confirmada', CURRENT_DATE - 30, 2450.00, 'seed@selaria.com')
    RETURNING id INTO c_id;
    INSERT INTO compra_itens (compra_id, produto_id, quantidade, preco_unitario, subtotal) VALUES
    (c_id, cabecada, 10, 70.00, 700.00),
    (c_id, forro, 10, 125.00, 1250.00),
    (c_id, queixeira, 20, 25.00, 500.00);
    INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email) VALUES
    (cabecada, 'Entrada', 'Compra', c_id, 10, 16, 'Entrada compra CP-2026-003', 'seed@selaria.com'),
    (forro, 'Entrada', 'Compra', c_id, 10, 15, 'Entrada compra CP-2026-003', 'seed@selaria.com'),
    (queixeira, 'Entrada', 'Compra', c_id, 20, 38, 'Entrada compra CP-2026-003', 'seed@selaria.com');
    INSERT INTO contas_pagar (fornecedor_id, compra_id, descricao, valor, vencimento, status)
    VALUES (f3, c_id, 'Pagamento compra CP-2026-003', 2450.00, CURRENT_DATE + 30, 'Aberto');
END $$;

DO $$
DECLARE
    c1 UUID; c2 UUID; c3 UUID; c4 UUID;
    sela UUID; bridao UUID; cabecada UUID; forro UUID; espora UUID; premium UUID;
    v_id UUID;
BEGIN
    SELECT id INTO c1 FROM clientes WHERE nome = 'João Cavalcante';
    SELECT id INTO c2 FROM clientes WHERE nome = 'Maria das Dores';
    SELECT id INTO c3 FROM clientes WHERE nome = 'Pedro Arreiro';
    SELECT id INTO c4 FROM clientes WHERE nome = 'Ana Maria';

    SELECT id INTO sela FROM produtos WHERE nome = 'Sela profissional';
    SELECT id INTO bridao FROM produtos WHERE nome = 'Bridão';
    SELECT id INTO cabecada FROM produtos WHERE nome = 'Cabeçada';
    SELECT id INTO forro FROM produtos WHERE nome = 'Forro oval';
    SELECT id INTO espora FROM produtos WHERE nome = 'Espora profissional';
    SELECT id INTO premium FROM produtos WHERE nome = 'Selas premium';

    INSERT INTO vendas (cliente_id, numero, tipo_venda, status, data_venda, valor_total, usuario_email)
    VALUES (c1, 'VD-2026-001', 'Revenda', 'Confirmada', CURRENT_DATE - 75, 920.00, 'seed@selaria.com')
    RETURNING id INTO v_id;
    INSERT INTO venda_itens (venda_id, produto_id, quantidade, preco_unitario, subtotal) VALUES
    (v_id, sela, 1, 850.00, 850.00),
    (v_id, bridao, 1, 70.00, 70.00);
    INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email) VALUES
    (sela, 'Saida', 'Venda', v_id, 1, 6, 'Saída venda VD-2026-001', 'seed@selaria.com'),
    (bridao, 'Saida', 'Venda', v_id, 1, 6, 'Saída venda VD-2026-001', 'seed@selaria.com');
    INSERT INTO contas_receber (cliente_id, venda_id, descricao, valor, vencimento, status, data_recebimento)
    VALUES (c1, v_id, 'Recebimento venda VD-2026-001', 920.00, CURRENT_DATE - 60, 'Pago', CURRENT_DATE - 60);

    INSERT INTO vendas (cliente_id, numero, tipo_venda, status, data_venda, valor_total, usuario_email)
    VALUES (c2, 'VD-2026-002', 'Atacado', 'Confirmada', CURRENT_DATE - 45, 234.00, 'seed@selaria.com')
    RETURNING id INTO v_id;
    INSERT INTO venda_itens (venda_id, produto_id, quantidade, preco_unitario, subtotal) VALUES
    (v_id, cabecada, 2, 117.00, 234.00);
    INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email)
    VALUES (cabecada, 'Saida', 'Venda', v_id, 2, 6, 'Saída venda VD-2026-002', 'seed@selaria.com');
    INSERT INTO contas_receber (cliente_id, venda_id, descricao, valor, vencimento, status)
    VALUES (c2, v_id, 'Recebimento venda VD-2026-002', 234.00, CURRENT_DATE + 10, 'Aberto');

    INSERT INTO vendas (cliente_id, numero, tipo_venda, status, data_venda, valor_total, usuario_email)
    VALUES (c3, 'VD-2026-003', 'Revenda', 'Confirmada', CURRENT_DATE - 20, 690.00, 'seed@selaria.com')
    RETURNING id INTO v_id;
    INSERT INTO venda_itens (venda_id, produto_id, quantidade, preco_unitario, subtotal) VALUES
    (v_id, forro, 2, 230.00, 460.00),
    (v_id, espora, 1, 230.00, 230.00);
    INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email) VALUES
    (forro, 'Saida', 'Venda', v_id, 2, 13, 'Saída venda VD-2026-003', 'seed@selaria.com'),
    (espora, 'Saida', 'Venda', v_id, 1, 9, 'Saída venda VD-2026-003', 'seed@selaria.com');
    INSERT INTO contas_receber (cliente_id, venda_id, descricao, valor, vencimento, status, data_recebimento)
    VALUES (c3, v_id, 'Recebimento venda VD-2026-003', 690.00, CURRENT_DATE - 5, 'Pago', CURRENT_DATE - 5);

    INSERT INTO vendas (cliente_id, numero, tipo_venda, status, data_venda, valor_total, usuario_email)
    VALUES (c4, 'VD-2026-004', 'Revenda', 'Confirmada', CURRENT_DATE - 5, 950.00, 'seed@selaria.com')
    RETURNING id INTO v_id;
    INSERT INTO venda_itens (venda_id, produto_id, quantidade, preco_unitario, subtotal) VALUES
    (v_id, premium, 1, 950.00, 950.00);
    INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email)
    VALUES (premium, 'Saida', 'Venda', v_id, 1, 3, 'Saída venda VD-2026-004', 'seed@selaria.com');
    INSERT INTO contas_receber (cliente_id, venda_id, descricao, valor, vencimento, status)
    VALUES (c4, v_id, 'Recebimento venda VD-2026-004', 950.00, CURRENT_DATE + 20, 'Aberto');
END $$;

DO $$
DECLARE
    c1 UUID; c2 UUID;
    queixeira UUID; bridao UUID;
    os_id UUID;
BEGIN
    SELECT id INTO c1 FROM clientes WHERE nome = 'Carlos das Esporas';
    SELECT id INTO c2 FROM clientes WHERE nome = 'Fernanda Cunha';
    SELECT id INTO queixeira FROM produtos WHERE nome = 'Queixeira';
    SELECT id INTO bridao FROM produtos WHERE nome = 'Bridão';

    INSERT INTO ordens_servico (cliente_id, numero, tipo_servico, descricao, status, data_abertura, data_finalizacao,
        valor_mao_obra, valor_pecas, valor_total, usuario_email)
    VALUES (c1, 'OS-2026-001', 'Conserto', 'Troca de queixeira e bridão', 'Finalizada',
        CURRENT_DATE - 40, CURRENT_DATE - 38, 120.00, 170.00, 290.00, 'seed@selaria.com')
    RETURNING id INTO os_id;
    INSERT INTO ordem_servico_itens (ordem_id, produto_id, quantidade, preco_unitario, subtotal) VALUES
    (os_id, queixeira, 2, 50.00, 100.00),
    (os_id, bridao, 1, 70.00, 70.00);
    INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email) VALUES
    (queixeira, 'Saida', 'Ordem_servico', os_id, 2, 18, 'Consumo OS-2026-001', 'seed@selaria.com'),
    (bridao, 'Saida', 'Ordem_servico', os_id, 1, 25, 'Consumo OS-2026-001', 'seed@selaria.com');
    INSERT INTO contas_receber (cliente_id, ordem_id, descricao, valor, vencimento, status, data_recebimento)
    VALUES (c1, os_id, 'Recebimento OS-2026-001', 290.00, CURRENT_DATE - 30, 'Pago', CURRENT_DATE - 30);

    INSERT INTO ordens_servico (cliente_id, numero, tipo_servico, descricao, status, data_abertura,
        valor_mao_obra, valor_pecas, valor_total, usuario_email)
    VALUES (c2, 'OS-2026-002', 'Ajuste', 'Ajuste de sela e troca de forro', 'Em_andamento',
        CURRENT_DATE - 3, 150.00, 0, 150.00, 'seed@selaria.com');
END $$;
