from __future__ import annotations

from datetime import date
from typing import Any, Optional

import pandas as pd

from db.connection import get_connection, query_df
from services import auditoria

# Categorias aceitas pelo banco (CHECK em contas_pagar / contas_receber).
CATEGORIAS_PAGAR = [
    "Compra de mercadoria", "Aluguel", "Energia e água", "Salários", "Impostos",
    "Manutenção", "Frete", "Marketing", "Outras despesas",
]
CATEGORIAS_RECEBER = ["Venda", "Serviço", "Rendimentos", "Outras receitas"]

# Estas só nascem dos módulos de origem, nunca de lançamento avulso:
# compra de mercadoria sem entrada no estoque (ou venda sem baixa) deixaria os módulos incoerentes.
_AUTOMATICAS = {"Compra de mercadoria": "Compras", "Venda": "Vendas", "Serviço": "Operacional"}
CATEGORIAS_PAGAR_AVULSAS = [c for c in CATEGORIAS_PAGAR if c not in _AUTOMATICAS]
CATEGORIAS_RECEBER_AVULSAS = [c for c in CATEGORIAS_RECEBER if c not in _AUTOMATICAS]

AGRUPAMENTOS = {"Dia": "day", "Semana": "week", "Mês": "month"}


def listar_contas_pagar(status: str | None = None):
    sql = """
        SELECT cp.id, cp.descricao, cp.categoria, cp.valor, cp.vencimento, cp.status,
               cp.data_pagamento, f.nome AS fornecedor, c.numero AS compra,
               (cp.compra_id IS NOT NULL) AS vinculada,
               (cp.status = 'Aberto' AND cp.vencimento < CURRENT_DATE) AS vencida,
               cp.usuario_email, cp.created_at
        FROM contas_pagar cp
        LEFT JOIN fornecedores f ON f.id = cp.fornecedor_id
        LEFT JOIN compras c ON c.id = cp.compra_id
        WHERE 1=1
    """
    params: list = []
    if status:
        sql += " AND cp.status = %s"
        params.append(status)
    sql += " ORDER BY cp.vencimento, cp.created_at"
    return query_df(sql, params or None)


def listar_contas_receber(status: str | None = None):
    sql = """
        SELECT cr.id, cr.descricao, cr.categoria, cr.valor, cr.vencimento, cr.status,
               cr.data_recebimento, cl.nome AS cliente,
               v.numero AS venda, o.numero AS ordem_servico,
               (cr.venda_id IS NOT NULL OR cr.ordem_id IS NOT NULL) AS vinculada,
               (cr.status = 'Aberto' AND cr.vencimento < CURRENT_DATE) AS vencida,
               cr.usuario_email, cr.created_at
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
    sql += " ORDER BY cr.vencimento, cr.created_at"
    return query_df(sql, params or None)


# ---------------------------------------------------------------------------
# Lançamentos avulsos (despesas e receitas que não vêm de compra/venda/OS)
# ---------------------------------------------------------------------------

def _validar_lancamento(descricao: str, valor: float, vencimento: date | None) -> str:
    descricao = (descricao or "").strip()
    if not descricao:
        raise ValueError("Informe a descrição.")
    if float(valor) <= 0:
        raise ValueError("O valor precisa ser maior que zero.")
    if vencimento is None:
        raise ValueError("Informe o vencimento.")
    return descricao


def criar_conta_pagar(
    descricao: str,
    valor: float,
    vencimento: date,
    categoria: str,
    fornecedor_id: Optional[str] = None,
    usuario_email: str = "",
) -> dict:
    descricao = _validar_lancamento(descricao, valor, vencimento)
    if categoria in _AUTOMATICAS:
        raise ValueError(
            f"{categoria} é lançada automaticamente pelo módulo {_AUTOMATICAS[categoria]}."
        )
    if categoria not in CATEGORIAS_PAGAR:
        raise ValueError(f"Categoria inválida: {categoria}")
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO contas_pagar
                    (fornecedor_id, descricao, valor, vencimento, status, categoria, usuario_email)
                VALUES (%s, %s, %s, %s, 'Aberto', %s, %s)
                RETURNING id
                """,
                (fornecedor_id or None, descricao, valor, vencimento, categoria,
                 usuario_email or None),
            )
            conta_id = cur.fetchone()[0]
            auditoria.registrar(
                cur, "conta_pagar", conta_id, "Lançada", descricao, None, "Aberto",
                {"valor": float(valor), "vencimento": vencimento, "categoria": categoria},
                usuario_email,
            )
            return {"id": str(conta_id)}


def criar_conta_receber(
    descricao: str,
    valor: float,
    vencimento: date,
    categoria: str,
    cliente_id: Optional[str] = None,
    usuario_email: str = "",
) -> dict:
    descricao = _validar_lancamento(descricao, valor, vencimento)
    if categoria in _AUTOMATICAS:
        raise ValueError(
            f"{categoria} é lançada automaticamente pelo módulo {_AUTOMATICAS[categoria]}."
        )
    if categoria not in CATEGORIAS_RECEBER:
        raise ValueError(f"Categoria inválida: {categoria}")
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO contas_receber
                    (cliente_id, descricao, valor, vencimento, status, categoria, usuario_email)
                VALUES (%s, %s, %s, %s, 'Aberto', %s, %s)
                RETURNING id
                """,
                (cliente_id or None, descricao, valor, vencimento, categoria,
                 usuario_email or None),
            )
            conta_id = cur.fetchone()[0]
            auditoria.registrar(
                cur, "conta_receber", conta_id, "Lançada", descricao, None, "Aberto",
                {"valor": float(valor), "vencimento": vencimento, "categoria": categoria},
                usuario_email,
            )
            return {"id": str(conta_id)}


# ---------------------------------------------------------------------------
# Baixa, edição e cancelamento
# ---------------------------------------------------------------------------

_TABELAS = {
    "conta_pagar": {
        "tabela": "contas_pagar",
        "data": "data_pagamento",
        "vinculo": "compra_id IS NOT NULL",
        "acao_baixa": "Paga",
    },
    "conta_receber": {
        "tabela": "contas_receber",
        "data": "data_recebimento",
        "vinculo": "(venda_id IS NOT NULL OR ordem_id IS NOT NULL)",
        "acao_baixa": "Recebida",
    },
}


def _travar_conta(cur, entidade: str, conta_id: str) -> dict[str, Any]:
    cfg = _TABELAS[entidade]
    cur.execute(
        f"""
        SELECT status, descricao, valor, vencimento, {cfg['vinculo']} AS vinculada
        FROM {cfg['tabela']} WHERE id = %s FOR UPDATE
        """,
        (conta_id,),
    )
    row = cur.fetchone()
    if not row:
        raise ValueError("Conta não encontrada.")
    status, descricao, valor, vencimento, vinculada = row
    return {
        "status": status, "descricao": descricao, "valor": float(valor),
        "vencimento": vencimento, "vinculada": bool(vinculada),
    }


def _baixar(entidade: str, conta_id: str, data_baixa: date | None, usuario_email: str) -> None:
    cfg = _TABELAS[entidade]
    data_baixa = data_baixa or date.today()
    if data_baixa > date.today():
        raise ValueError("A data da baixa não pode estar no futuro.")
    with get_connection() as conn:
        with conn.cursor() as cur:
            conta = _travar_conta(cur, entidade, conta_id)
            if conta["status"] != "Aberto":
                raise ValueError("Esta conta não está aberta.")
            cur.execute(
                f"""
                UPDATE {cfg['tabela']}
                SET status = 'Pago', {cfg['data']} = %s, updated_at = NOW()
                WHERE id = %s
                """,
                (data_baixa, conta_id),
            )
            atraso = (data_baixa - conta["vencimento"]).days
            auditoria.registrar(
                cur, entidade, conta_id, cfg["acao_baixa"], conta["descricao"], "Aberto", "Pago",
                {"valor": conta["valor"], "data": data_baixa, "dias_atraso": max(atraso, 0)},
                usuario_email,
            )


def pagar_conta(conta_id: str, data_pagamento: date | None = None, usuario_email: str = "") -> None:
    _baixar("conta_pagar", conta_id, data_pagamento, usuario_email)


def receber_conta(
    conta_id: str, data_recebimento: date | None = None, usuario_email: str = ""
) -> None:
    _baixar("conta_receber", conta_id, data_recebimento, usuario_email)


def _atualizar_conta(
    entidade: str,
    conta_id: str,
    descricao: str,
    valor: float,
    vencimento: date,
    usuario_email: str,
) -> None:
    cfg = _TABELAS[entidade]
    descricao = (descricao or "").strip()
    if not descricao:
        raise ValueError("Informe a descrição.")
    if float(valor) <= 0:
        raise ValueError("O valor precisa ser maior que zero.")
    with get_connection() as conn:
        with conn.cursor() as cur:
            conta = _travar_conta(cur, entidade, conta_id)
            if conta["status"] != "Aberto":
                raise ValueError("Só é possível editar contas abertas.")
            if conta["vinculada"] and abs(float(valor) - conta["valor"]) > 0.005:
                raise ValueError(
                    "O valor desta conta vem do documento de origem e não pode ser alterado aqui."
                )
            mudancas = {}
            for campo, novo in (("descricao", descricao), ("valor", float(valor)),
                                ("vencimento", vencimento)):
                if conta[campo] != novo:
                    mudancas[campo] = {"de": conta[campo], "para": novo}
            if not mudancas:
                return
            cur.execute(
                f"""
                UPDATE {cfg['tabela']}
                SET descricao = %s, valor = %s, vencimento = %s, updated_at = NOW()
                WHERE id = %s
                """,
                (descricao, valor, vencimento, conta_id),
            )
            auditoria.registrar(
                cur, entidade, conta_id, "Editada", descricao, "Aberto", "Aberto",
                mudancas, usuario_email,
            )


def atualizar_conta_pagar(
    conta_id: str, descricao: str, valor: float, vencimento: date, usuario_email: str = ""
) -> None:
    _atualizar_conta("conta_pagar", conta_id, descricao, valor, vencimento, usuario_email)


def atualizar_conta_receber(
    conta_id: str, descricao: str, valor: float, vencimento: date, usuario_email: str = ""
) -> None:
    _atualizar_conta("conta_receber", conta_id, descricao, valor, vencimento, usuario_email)


def _cancelar(entidade: str, conta_id: str, motivo: str, usuario_email: str) -> None:
    cfg = _TABELAS[entidade]
    motivo = (motivo or "").strip()
    if not motivo:
        raise ValueError("Informe o motivo do cancelamento.")
    with get_connection() as conn:
        with conn.cursor() as cur:
            conta = _travar_conta(cur, entidade, conta_id)
            if conta["status"] != "Aberto":
                raise ValueError("Só é possível cancelar contas abertas.")
            cur.execute(
                f"UPDATE {cfg['tabela']} SET status = 'Cancelado', updated_at = NOW() WHERE id = %s",
                (conta_id,),
            )
            auditoria.registrar(
                cur, entidade, conta_id, "Cancelada", conta["descricao"], "Aberto", "Cancelado",
                {"motivo": motivo, "valor": conta["valor"]}, usuario_email,
            )


def cancelar_conta_pagar(conta_id: str, motivo: str = "", usuario_email: str = "") -> None:
    _cancelar("conta_pagar", conta_id, motivo, usuario_email)


def cancelar_conta_receber(conta_id: str, motivo: str = "", usuario_email: str = "") -> None:
    _cancelar("conta_receber", conta_id, motivo, usuario_email)


# ---------------------------------------------------------------------------
# Consolidação
# ---------------------------------------------------------------------------

def resumo_financeiro() -> dict:
    df = query_df(
        """
        SELECT
          (SELECT COALESCE(SUM(valor),0) FROM contas_pagar WHERE status = 'Aberto') AS a_pagar,
          (SELECT COALESCE(SUM(valor),0) FROM contas_receber WHERE status = 'Aberto') AS a_receber,
          (SELECT COALESCE(SUM(valor),0) FROM contas_pagar
             WHERE status = 'Aberto' AND vencimento < CURRENT_DATE) AS vencido_pagar,
          (SELECT COALESCE(SUM(valor),0) FROM contas_receber
             WHERE status = 'Aberto' AND vencimento < CURRENT_DATE) AS vencido_receber,
          (SELECT COALESCE(SUM(valor),0) FROM contas_pagar
             WHERE status = 'Pago' AND data_pagamento >= date_trunc('month', CURRENT_DATE)) AS pago_mes,
          (SELECT COALESCE(SUM(valor),0) FROM contas_receber
             WHERE status = 'Pago' AND data_recebimento >= date_trunc('month', CURRENT_DATE)) AS recebido_mes,
          (SELECT COALESCE(SUM(valor_total),0) FROM vendas WHERE status = 'Confirmada'
             AND data_venda >= date_trunc('month', CURRENT_DATE)) AS vendas_mes,
          (SELECT COALESCE(SUM(valor_total),0) FROM compras WHERE status = 'Confirmada'
             AND data_compra >= date_trunc('month', CURRENT_DATE)) AS compras_mes,
          (SELECT COALESCE(SUM(valor_total),0) FROM ordens_servico WHERE status = 'Finalizada'
             AND data_finalizacao >= date_trunc('month', CURRENT_DATE)) AS servicos_mes,
          (SELECT COALESCE(SUM(CASE WHEN tipo = 'Entrada' THEN valor ELSE -valor END),0)
             FROM vw_fluxo_caixa) AS saldo_caixa
        """
    )
    row = {k: float(v) for k, v in df.iloc[0].to_dict().items()}
    row["saldo_projetado"] = row["saldo_caixa"] + row["a_receber"] - row["a_pagar"]
    return row


def fluxo_caixa(inicio: date, fim: date, agrupamento: str = "month") -> pd.DataFrame:
    """Entradas e saídas por período: realizado (contas quitadas) e previsto (abertas).

    `saldo_acumulado` parte do saldo de caixa existente antes de `inicio`.
    """
    if agrupamento not in AGRUPAMENTOS.values():
        raise ValueError("Agrupamento inválido")
    if fim < inicio:
        raise ValueError("A data final precisa ser depois da inicial.")
    df = query_df(
        """
        WITH periodos AS (
            SELECT generate_series(
                date_trunc(%(g)s, %(ini)s::date),
                date_trunc(%(g)s, %(fim)s::date),
                ('1 ' || %(g)s)::interval
            )::date AS periodo
        ),
        realizado AS (
            SELECT date_trunc(%(g)s, data)::date AS periodo,
                   SUM(valor) FILTER (WHERE tipo = 'Entrada') AS entradas,
                   SUM(valor) FILTER (WHERE tipo = 'Saida')   AS saidas
            FROM vw_fluxo_caixa
            WHERE data BETWEEN %(ini)s AND %(fim)s
            GROUP BY 1
        ),
        previsto AS (
            SELECT date_trunc(%(g)s, vencimento)::date AS periodo,
                   SUM(valor) FILTER (WHERE lado = 'R') AS entradas_previstas,
                   SUM(valor) FILTER (WHERE lado = 'P') AS saidas_previstas
            FROM (
                SELECT 'R' AS lado, valor, vencimento FROM contas_receber WHERE status = 'Aberto'
                UNION ALL
                SELECT 'P', valor, vencimento FROM contas_pagar WHERE status = 'Aberto'
            ) abertas
            WHERE vencimento BETWEEN %(ini)s AND %(fim)s
            GROUP BY 1
        )
        SELECT p.periodo,
               COALESCE(r.entradas, 0) AS entradas,
               COALESCE(r.saidas, 0)   AS saidas,
               COALESCE(v.entradas_previstas, 0) AS entradas_previstas,
               COALESCE(v.saidas_previstas, 0)   AS saidas_previstas
        FROM periodos p
        LEFT JOIN realizado r USING (periodo)
        LEFT JOIN previsto v USING (periodo)
        ORDER BY p.periodo
        """,
        {"g": agrupamento, "ini": inicio, "fim": fim},
    )
    anterior = query_df(
        """
        SELECT COALESCE(SUM(CASE WHEN tipo = 'Entrada' THEN valor ELSE -valor END), 0) AS saldo
        FROM vw_fluxo_caixa WHERE data < %s
        """,
        (inicio,),
    )
    saldo_inicial = float(anterior.iloc[0]["saldo"])
    for col in ("entradas", "saidas", "entradas_previstas", "saidas_previstas"):
        df[col] = df[col].astype(float)
    df["saldo"] = df["entradas"] - df["saidas"]
    df["saldo_acumulado"] = saldo_inicial + df["saldo"].cumsum()
    df.attrs["saldo_inicial"] = saldo_inicial
    return df


def fluxo_por_categoria(inicio: date, fim: date) -> pd.DataFrame:
    return query_df(
        """
        SELECT tipo, categoria, SUM(valor) AS valor, COUNT(*) AS lancamentos
        FROM vw_fluxo_caixa
        WHERE data BETWEEN %s AND %s
        GROUP BY tipo, categoria
        ORDER BY tipo, valor DESC
        """,
        (inicio, fim),
    )


def movimentos_caixa(inicio: date, fim: date) -> pd.DataFrame:
    return query_df(
        """
        SELECT data, tipo, categoria, descricao, valor
        FROM vw_fluxo_caixa
        WHERE data BETWEEN %s AND %s
        ORDER BY data DESC, tipo
        """,
        (inicio, fim),
    )
