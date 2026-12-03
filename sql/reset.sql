DROP TABLE IF EXISTS
    contas_receber,
    contas_pagar,
    estoque_movimentacoes,
    ordem_servico_itens,
    ordens_servico,
    venda_itens,
    vendas,
    compra_itens,
    compras,
    produtos,
    fornecedores,
    clientes
CASCADE;

DROP TYPE IF EXISTS
    categoria_produto,
    status_compra,
    status_venda,
    tipo_venda,
    status_os,
    tipo_servico,
    tipo_movimentacao,
    origem_movimentacao,
    status_financeiro
CASCADE;
