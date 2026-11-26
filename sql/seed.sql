-- Seed Selaria Horizonte - dados suficientes para análise temporal (2ª VA)
-- Preferível em banco vazio após schema.sql. Blocos de documentos usam números fixos.

INSERT INTO clientes (nome, documento, telefone, email, endereco) VALUES
('João Cavalcante', '111.111.111-11', '87999001122', 'joao@email.com', 'Serra Talhada - PE'),
('Maria das Couves', '222.222.222-22', '87999003344', 'maria@email.com', 'Garanhuns - PE'),
('Pedro Arreiro', '333.333.333-33', '87999005566', 'pedro@email.com', 'Caruaru - PE'),
('Ana Laço', '444.444.444-44', '87999007788', 'ana@email.com', 'Petrolina - PE'),
('Carlos Espora', '555.555.555-55', '87999009900', 'carlos@email.com', 'Recife - PE'),
('Fernanda Bridão', '666.666.666-66', '87999112233', 'fernanda@email.com', 'Bom Conselho - PE'),
('Rafael Freio', '777.777.777-77', '87999114455', 'rafael@email.com', 'Salgueiro - PE'),
('Juliana Manta', '888.888.888-88', '87999116677', 'juliana@email.com', 'Arcoverde - PE');

INSERT INTO fornecedores (nome, documento, telefone, email, endereco) VALUES
('Couro Nordeste LTDA', '12.345.678/0001-90', '8133331111', 'vendas@couronordeste.com', 'Recife - PE'),
('Metalurgica Cavalo Forte', '98.765.432/0001-10', '8133332222', 'contato@cavaloforte.com', 'Jaboatão - PE'),
('Arreios Sul Import', '11.222.333/0001-44', '5133333333', 'import@arreiosul.com', 'Porto Alegre - RS'),
('Fibras e Mantas PE', '22.333.444/0001-55', '8733334444', 'mantas@fibraspe.com', 'Garanhuns - PE');

-- estoque_atual = saldo FINAL após todas as movimentações deste seed
INSERT INTO produtos (nome, categoria, descricao, unidade, preco_custo, preco_venda, estoque_atual, estoque_minimo) VALUES
('Sela Australiana Premium', 'sela', 'Sela australiana couro legítimo', 'UN', 1200.00, 2200.00, 7, 2),
('Sela Quarto de Milha', 'sela', 'Sela western tradicional', 'UN', 950.00, 1800.00, 5, 2),
('Freio Champion Bocado Médio', 'freio', 'Freio inox bocado médio', 'UN', 85.00, 160.00, 24, 5),
('Freio Argola Simples', 'freio', 'Freio básico argola', 'UN', 45.00, 90.00, 30, 8),
('Estribo Alumínio Par', 'estribo', 'Par de estribos alumínio', 'PAR', 60.00, 120.00, 20, 4),
('Estribo Inox Reforçado', 'estribo', 'Par estribos inox', 'PAR', 95.00, 180.00, 12, 3),
('Cabeçada Couro Completa', 'cabecada', 'Cabeçada com rédeas', 'UN', 110.00, 210.00, 16, 4),
('Cabeçada Nylon', 'cabecada', 'Cabeçada nylon resistente', 'UN', 40.00, 85.00, 22, 5),
('Manta Feltro Espessa', 'manta', 'Manta feltro 80x90', 'UN', 55.00, 110.00, 13, 4),
('Manta Gel Anti-impacto', 'manta', 'Manta gel terapêutica', 'UN', 90.00, 175.00, 10, 3),
('Espora Inox Adulto', 'acessorio', 'Par esporas inox', 'PAR', 35.00, 75.00, 39, 10),
('Laço Torcido 12m', 'acessorio', 'Laço profissional 12 metros', 'UN', 70.00, 140.00, 14, 3),
('Fivela de Reposição 2cm', 'peca_reparo', 'Fivela metal 2cm', 'UN', 5.00, 12.00, 108, 20),
('Correia Couro 1m', 'peca_reparo', 'Correia couro para conserto', 'UN', 8.00, 18.00, 78, 15),
('Espuma Assento Sela', 'peca_reparo', 'Espuma reposição assento', 'UN', 25.00, 55.00, 20, 5);

-- Compras confirmadas (meses anteriores)
DO $$
DECLARE
    f1 UUID; f2 UUID; f3 UUID;
    p1 UUID; p2 UUID; p3 UUID; p4 UUID; p5 UUID;
    c_id UUID;
BEGIN
    SELECT id INTO f1 FROM fornecedores WHERE nome LIKE 'Couro Nordeste%' LIMIT 1;
    SELECT id INTO f2 FROM fornecedores WHERE nome LIKE 'Metalurgica%' LIMIT 1;
    SELECT id INTO f3 FROM fornecedores WHERE nome LIKE 'Arreios Sul%' LIMIT 1;

    SELECT id INTO p1 FROM produtos WHERE nome LIKE 'Sela Australiana%' LIMIT 1;
    SELECT id INTO p2 FROM produtos WHERE nome LIKE 'Freio Champion%' LIMIT 1;
    SELECT id INTO p3 FROM produtos WHERE nome LIKE 'Cabeçada Couro%' LIMIT 1;
    SELECT id INTO p4 FROM produtos WHERE nome LIKE 'Manta Feltro%' LIMIT 1;
    SELECT id INTO p5 FROM produtos WHERE nome LIKE 'Fivela%' LIMIT 1;

    IF f1 IS NULL OR p1 IS NULL THEN
        RAISE EXCEPTION 'Seed: cadastros base não encontrados (rode após popular clientes/fornecedores/produtos)';
    END IF;

    -- Compra 1: prior 5 + 3 = 8
    INSERT INTO compras (fornecedor_id, numero, status, data_compra, valor_total, usuario_email)
    VALUES (f1, 'CP-2026-001', 'confirmada', CURRENT_DATE - 90, 3600.00, 'seed@selaria.com')
    RETURNING id INTO c_id;
    INSERT INTO compra_itens (compra_id, produto_id, quantidade, preco_unitario, subtotal) VALUES
    (c_id, p1, 3, 1200.00, 3600.00);
    INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email)
    VALUES (p1, 'entrada', 'compra', c_id, 3, 8, 'Entrada compra CP-2026-001', 'seed@selaria.com');
    INSERT INTO contas_pagar (fornecedor_id, compra_id, descricao, valor, vencimento, status, data_pagamento)
    VALUES (f1, c_id, 'Pagamento compra CP-2026-001', 3600.00, CURRENT_DATE - 60, 'pago', CURRENT_DATE - 60);

    -- Compra 2: prior 5 + 20 = 25
    INSERT INTO compras (fornecedor_id, numero, status, data_compra, valor_total, usuario_email)
    VALUES (f2, 'CP-2026-002', 'confirmada', CURRENT_DATE - 60, 1700.00, 'seed@selaria.com')
    RETURNING id INTO c_id;
    INSERT INTO compra_itens (compra_id, produto_id, quantidade, preco_unitario, subtotal) VALUES
    (c_id, p2, 20, 85.00, 1700.00);
    INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email)
    VALUES (p2, 'entrada', 'compra', c_id, 20, 25, 'Entrada compra CP-2026-002', 'seed@selaria.com');
    INSERT INTO contas_pagar (fornecedor_id, compra_id, descricao, valor, vencimento, status)
    VALUES (f2, c_id, 'Pagamento compra CP-2026-002', 1700.00, CURRENT_DATE + 15, 'aberto');

    -- Compra 3: cabeçada 8+10=18, manta 5+10=15, fivela 0+110=110
    INSERT INTO compras (fornecedor_id, numero, status, data_compra, valor_total, usuario_email)
    VALUES (f3, 'CP-2026-003', 'confirmada', CURRENT_DATE - 30, 2200.00, 'seed@selaria.com')
    RETURNING id INTO c_id;
    INSERT INTO compra_itens (compra_id, produto_id, quantidade, preco_unitario, subtotal) VALUES
    (c_id, p3, 10, 110.00, 1100.00),
    (c_id, p4, 10, 55.00, 550.00),
    (c_id, p5, 110, 5.00, 550.00);
    INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email) VALUES
    (p3, 'entrada', 'compra', c_id, 10, 18, 'Entrada compra CP-2026-003', 'seed@selaria.com'),
    (p4, 'entrada', 'compra', c_id, 10, 15, 'Entrada compra CP-2026-003', 'seed@selaria.com'),
    (p5, 'entrada', 'compra', c_id, 110, 110, 'Entrada compra CP-2026-003', 'seed@selaria.com');
    INSERT INTO contas_pagar (fornecedor_id, compra_id, descricao, valor, vencimento, status)
    VALUES (f3, c_id, 'Pagamento compra CP-2026-003', 2200.00, CURRENT_DATE + 30, 'aberto');
END $$;

-- Vendas confirmadas
DO $$
DECLARE
    c1 UUID; c2 UUID; c3 UUID; c4 UUID;
    p1 UUID; p2 UUID; p3 UUID; p4 UUID; p5 UUID;
    v_id UUID;
BEGIN
    SELECT id INTO c1 FROM clientes WHERE nome = 'João Cavalcante';
    SELECT id INTO c2 FROM clientes WHERE nome = 'Maria das Couves';
    SELECT id INTO c3 FROM clientes WHERE nome = 'Pedro Arreiro';
    SELECT id INTO c4 FROM clientes WHERE nome = 'Ana Laço';

    SELECT id INTO p1 FROM produtos WHERE nome LIKE 'Sela Australiana%' LIMIT 1;
    SELECT id INTO p2 FROM produtos WHERE nome LIKE 'Freio Champion%' LIMIT 1;
    SELECT id INTO p3 FROM produtos WHERE nome LIKE 'Cabeçada Couro%' LIMIT 1;
    SELECT id INTO p4 FROM produtos WHERE nome LIKE 'Manta Feltro%' LIMIT 1;
    SELECT id INTO p5 FROM produtos WHERE nome LIKE 'Espora Inox%' LIMIT 1;

    -- 8 - 1 = 7; 25 - 1 = 24
    INSERT INTO vendas (cliente_id, numero, status, data_venda, valor_total, usuario_email)
    VALUES (c1, 'VD-2026-001', 'confirmada', CURRENT_DATE - 75, 2360.00, 'seed@selaria.com')
    RETURNING id INTO v_id;
    INSERT INTO venda_itens (venda_id, produto_id, quantidade, preco_unitario, subtotal) VALUES
    (v_id, p1, 1, 2200.00, 2200.00),
    (v_id, p2, 1, 160.00, 160.00);
    INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email) VALUES
    (p1, 'saida', 'venda', v_id, 1, 7, 'Saída venda VD-2026-001', 'seed@selaria.com'),
    (p2, 'saida', 'venda', v_id, 1, 24, 'Saída venda VD-2026-001', 'seed@selaria.com');
    INSERT INTO contas_receber (cliente_id, venda_id, descricao, valor, vencimento, status, data_recebimento)
    VALUES (c1, v_id, 'Recebimento venda VD-2026-001', 2360.00, CURRENT_DATE - 60, 'pago', CURRENT_DATE - 60);

    -- 18 - 2 = 16
    INSERT INTO vendas (cliente_id, numero, status, data_venda, valor_total, usuario_email)
    VALUES (c2, 'VD-2026-002', 'confirmada', CURRENT_DATE - 45, 420.00, 'seed@selaria.com')
    RETURNING id INTO v_id;
    INSERT INTO venda_itens (venda_id, produto_id, quantidade, preco_unitario, subtotal) VALUES
    (v_id, p3, 2, 210.00, 420.00);
    INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email)
    VALUES (p3, 'saida', 'venda', v_id, 2, 16, 'Saída venda VD-2026-002', 'seed@selaria.com');
    INSERT INTO contas_receber (cliente_id, venda_id, descricao, valor, vencimento, status)
    VALUES (c2, v_id, 'Recebimento venda VD-2026-002', 420.00, CURRENT_DATE + 10, 'aberto');

    -- 15 - 2 = 13; 40 - 1 = 39
    INSERT INTO vendas (cliente_id, numero, status, data_venda, valor_total, usuario_email)
    VALUES (c3, 'VD-2026-003', 'confirmada', CURRENT_DATE - 20, 295.00, 'seed@selaria.com')
    RETURNING id INTO v_id;
    INSERT INTO venda_itens (venda_id, produto_id, quantidade, preco_unitario, subtotal) VALUES
    (v_id, p4, 2, 110.00, 220.00),
    (v_id, p5, 1, 75.00, 75.00);
    INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email) VALUES
    (p4, 'saida', 'venda', v_id, 2, 13, 'Saída venda VD-2026-003', 'seed@selaria.com'),
    (p5, 'saida', 'venda', v_id, 1, 39, 'Saída venda VD-2026-003', 'seed@selaria.com');
    INSERT INTO contas_receber (cliente_id, venda_id, descricao, valor, vencimento, status, data_recebimento)
    VALUES (c3, v_id, 'Recebimento venda VD-2026-003', 295.00, CURRENT_DATE - 5, 'pago', CURRENT_DATE - 5);

    -- 6 - 1 = 5
    INSERT INTO vendas (cliente_id, numero, status, data_venda, valor_total, usuario_email)
    VALUES (c4, 'VD-2026-004', 'confirmada', CURRENT_DATE - 5, 1800.00, 'seed@selaria.com')
    RETURNING id INTO v_id;
    INSERT INTO venda_itens (venda_id, produto_id, quantidade, preco_unitario, subtotal)
    SELECT v_id, id, 1, 1800.00, 1800.00 FROM produtos WHERE nome LIKE 'Sela Quarto%' LIMIT 1;
    INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email)
    SELECT id, 'saida', 'venda', v_id, 1, 5, 'Saída venda VD-2026-004', 'seed@selaria.com'
    FROM produtos WHERE nome LIKE 'Sela Quarto%' LIMIT 1;
    INSERT INTO contas_receber (cliente_id, venda_id, descricao, valor, vencimento, status)
    VALUES (c4, v_id, 'Recebimento venda VD-2026-004', 1800.00, CURRENT_DATE + 20, 'aberto');
END $$;

-- Ordens de serviço
DO $$
DECLARE
    c1 UUID; c2 UUID;
    peca UUID; correia UUID;
    os_id UUID;
BEGIN
    SELECT id INTO c1 FROM clientes WHERE nome = 'Carlos Espora';
    SELECT id INTO c2 FROM clientes WHERE nome = 'Fernanda Bridão';
    SELECT id INTO peca FROM produtos WHERE nome LIKE 'Fivela%' LIMIT 1;
    SELECT id INTO correia FROM produtos WHERE nome LIKE 'Correia%' LIMIT 1;

    -- fivela 110 - 2 = 108; correia 80 - 2 = 78
    INSERT INTO ordens_servico (cliente_id, numero, tipo_servico, descricao, status, data_abertura, data_finalizacao,
        valor_mao_obra, valor_pecas, valor_total, usuario_email)
    VALUES (c1, 'OS-2026-001', 'conserto', 'Troca de fivelas e correias na sela', 'finalizada',
        CURRENT_DATE - 40, CURRENT_DATE - 38, 120.00, 60.00, 180.00, 'seed@selaria.com')
    RETURNING id INTO os_id;
    INSERT INTO ordem_servico_itens (ordem_id, produto_id, quantidade, preco_unitario, subtotal) VALUES
    (os_id, peca, 2, 12.00, 24.00),
    (os_id, correia, 2, 18.00, 36.00);
    INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email) VALUES
    (peca, 'saida', 'ordem_servico', os_id, 2, 108, 'Consumo OS-2026-001', 'seed@selaria.com'),
    (correia, 'saida', 'ordem_servico', os_id, 2, 78, 'Consumo OS-2026-001', 'seed@selaria.com');
    INSERT INTO contas_receber (cliente_id, ordem_id, descricao, valor, vencimento, status, data_recebimento)
    VALUES (c1, os_id, 'Recebimento OS-2026-001', 180.00, CURRENT_DATE - 30, 'pago', CURRENT_DATE - 30);

    INSERT INTO ordens_servico (cliente_id, numero, tipo_servico, descricao, status, data_abertura,
        valor_mao_obra, valor_pecas, valor_total, usuario_email)
    VALUES (c2, 'OS-2026-002', 'ajuste', 'Ajuste de estribos e reforço de assento', 'em_andamento',
        CURRENT_DATE - 3, 150.00, 0, 150.00, 'seed@selaria.com');
END $$;
