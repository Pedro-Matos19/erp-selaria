"""Contas a pagar/receber e consolidação financeira."""

from __future__ import annotations

from datetime import date

from db.connection import execute, query_df


def listar_contas_pagar(status: str | None = None):
    sql = """
        SELECT cp.id, cp.descricao, cp.valor, cp.vencimento, cp.status,
               cp.data_pagamento, f.nome AS fornecedor, c.numero AS compra
        FROM contas_pagar cp
        LEFT JOIN fornecedores f ON f.id = cp.fornecedor_id
        LEFT JOIN compras c ON c.id = cp.compra_id
        WHERE 1=1
    """
    params: list = []
    if status:
        sql += " AND cp.status = %s"
        params.append(status)
    sql += " ORDER BY cp.vencimento"
    return query_df(sql, params or None)


def listar_contas_receber(status: str | None = None):
    sql = """
        SELECT cr.id, cr.descricao, cr.valor, cr.vencimento, cr.status,
               cr.data_recebimento, cl.nome AS cliente,
               v.numero AS venda, o.numero AS ordem_servico
        FROM contas_receber cr
        LEFT JOIN clientes cl ON cl.id = cr.cliente_id
        LEFT JOIN vendas v ON v.id = cr.venda_id
        LEFT JOIN ordens_servico o ON o.id = cr.ordem_id
        WHERE 1=1
    """
    params: list = []
    if status:
        sql += " AND cr.status = %s"
        params.append(status)
    sql += " ORDER BY cr.vencimento"
    return query_df(sql, params or None)


def pagar_conta(conta_id: str, data_pagamento: date | None = None) -> None:
    data_pagamento = data_pagamento or date.today()
    n = execute(
        """
        UPDATE contas_pagar
        SET status = 'pago', data_pagamento = %s, updated_at = NOW()
        WHERE id = %s AND status = 'aberto'
        """,
        (data_pagamento, conta_id),
    )
    if n == 0:
        raise ValueError("Conta a pagar não encontrada ou já quitada")


def receber_conta(conta_id: str, data_recebimento: date | None = None) -> None:
    data_recebimento = data_recebimento or date.today()
    n = execute(
        """
        UPDATE contas_receber
        SET status = 'pago', data_recebimento = %s, updated_at = NOW()
        WHERE id = %s AND status = 'aberto'
        """,
        (data_recebimento, conta_id),
    )
    if n == 0:
        raise ValueError("Conta a receber não encontrada ou já quitada")


def cancelar_conta_pagar(conta_id: str) -> None:
    n = execute(
        """
        UPDATE contas_pagar
        SET status = 'cancelado', updated_at = NOW()
        WHERE id = %s AND status = 'aberto'
        """,
        (conta_id,),
    )
    if n == 0:
        raise ValueError("Conta a pagar não encontrada ou não está aberta")


def cancelar_conta_receber(conta_id: str) -> None:
    n = execute(
        """
        UPDATE contas_receber
        SET status = 'cancelado', updated_at = NOW()
        WHERE id = %s AND status = 'aberto'
        """,
        (conta_id,),
    )
    if n == 0:
        raise ValueError("Conta a receber não encontrada ou não está aberta")


def resumo_financeiro() -> dict:
    df = query_df(
        """
        SELECT
          (SELECT COALESCE(SUM(valor),0) FROM contas_pagar WHERE status = 'aberto') AS a_pagar,
          (SELECT COALESCE(SUM(valor),0) FROM contas_receber WHERE status = 'aberto') AS a_receber,
          (SELECT COALESCE(SUM(valor),0) FROM contas_pagar
             WHERE status = 'pago' AND data_pagamento >= date_trunc('month', CURRENT_DATE)) AS pago_mes,
          (SELECT COALESCE(SUM(valor),0) FROM contas_receber
             WHERE status = 'pago' AND data_recebimento >= date_trunc('month', CURRENT_DATE)) AS recebido_mes,
          (SELECT COALESCE(SUM(valor_total),0) FROM vendas WHERE status = 'confirmada'
             AND data_venda >= date_trunc('month', CURRENT_DATE)) AS vendas_mes,
          (SELECT COALESCE(SUM(valor_total),0) FROM compras WHERE status = 'confirmada'
             AND data_compra >= date_trunc('month', CURRENT_DATE)) AS compras_mes,
          (SELECT COALESCE(SUM(valor_total),0) FROM ordens_servico WHERE status = 'finalizada'
             AND data_finalizacao >= date_trunc('month', CURRENT_DATE)) AS servicos_mes
        """
    )
    row = df.iloc[0].to_dict()
    row["saldo_projetado"] = float(row["a_receber"]) - float(row["a_pagar"])
    return row
