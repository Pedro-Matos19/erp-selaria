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

-- Estoque inicial entra no histórico, como no app (o saldo sempre bate com as movimentações)
INSERT INTO estoque_movimentacoes (produto_id, tipo, origem, quantidade, saldo_apos, observacao, usuario_email)
SELECT id, 'Entrada', 'Ajuste_manual', estoque_atual, estoque_atual, 'Estoque inicial', 'selaria@gmail.com'
FROM produtos
WHERE estoque_atual > 0;

-- Histórico operacional (compras, vendas, OS, financeiro) com volume para a 2ª VA:
--   python scripts/gerar_historico.py --confirmar
