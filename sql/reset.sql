DROP VIEW IF EXISTS vw_fluxo_caixa;

DROP TABLE IF EXISTS
    historico_eventos,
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

DROP FUNCTION IF EXISTS bloquear_alteracao_historico();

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
