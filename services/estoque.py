"""Movimentações e consulta de estoque."""

from __future__ import annotations

from typing import Optional

from db.connection import execute, execute_returning, get_connection, query_df


def listar_saldos(abaixo_minimo: bool = False):
    sql = """
        SELECT id, nome, categoria, unidade, estoque_atual, estoque_minimo,
               preco_custo, preco_venda,
               (estoque_atual <= estoque_minimo) AS abaixo_minimo
        FROM produtos
        WHERE ativo = TRUE
    """
    if abaixo_minimo:
        sql += " AND estoque_atual <= estoque_minimo"
    sql += " ORDER BY nome"
    return query_df(sql)


def historico(produto_id: Optional[str] = None, limite: int = 200):
    sql = """
        SELECT m.created_at, p.nome AS produto, m.tipo, m.origem,
               m.quantidade, m.saldo_apos, m.observacao, m.usuario_email
        FROM estoque_movimentacoes m
        JOIN produtos p ON p.id = m.produto_id
    """
    params: list = []
    if produto_id:
        sql += " WHERE m.produto_id = %s"
        params.append(produto_id)
    sql += " ORDER BY m.created_at DESC LIMIT %s"
    params.append(limite)
    return query_df(sql, params)


def _saldo_atual(cur, produto_id: str) -> float:
    cur.execute("SELECT estoque_atual FROM produtos WHERE id = %s FOR UPDATE", (produto_id,))
    row = cur.fetchone()
    if not row:
        raise ValueError("Produto não encontrado")
    return float(row[0])


def registrar_movimentacao(
    produto_id: str,
    tipo: str,
    origem: str,
    quantidade: float,
    origem_id: Optional[str] = None,
    observacao: str = "",
    usuario_email: str = "",
    cur=None,
) -> dict:
    """Registra entrada/saída. Se cur for passado, usa a mesma transação."""
    if tipo not in ("entrada", "saida"):
        raise ValueError("Tipo deve ser entrada ou saida")
    if quantidade <= 0:
        raise ValueError("Quantidade deve ser positiva")

    def _run(c):
        saldo = _saldo_atual(c, produto_id)
        if tipo == "saida":
            if saldo < quantidade:
                raise ValueError(
                    f"Estoque insuficiente. Disponível: {saldo}, solicitado: {quantidade}"
                )
            novo = saldo - quantidade
            c.execute(
                "UPDATE produtos SET estoque_atual = %s, updated_at = NOW() WHERE id = %s",
                (novo, produto_id),
            )
        else:
            novo = saldo + quantidade
            c.execute(
                "UPDATE produtos SET estoque_atual = %s, updated_at = NOW() WHERE id = %s",
                (novo, produto_id),
            )

        c.execute(
            """
            INSERT INTO estoque_movimentacoes
                (produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id, saldo_apos
            """,
            (
                produto_id, tipo, origem, origem_id, quantidade, novo,
                observacao or None, usuario_email or None,
            ),
        )
        row = c.fetchone()
        return {"id": row[0], "saldo_apos": float(row[1])}

    if cur is not None:
        return _run(cur)

    with get_connection() as conn:
        with conn.cursor() as c:
            return _run(c)


def ajuste_manual(
    produto_id: str,
    nova_quantidade: float,
    observacao: str,
    usuario_email: str = "",
) -> dict:
    if nova_quantidade < 0:
        raise ValueError("Saldo não pode ser negativo")
    with get_connection() as conn:
        with conn.cursor() as cur:
            atual = _saldo_atual(cur, produto_id)
            diff = nova_quantidade - atual
            if diff == 0:
                return {"saldo_apos": atual, "alterado": False}
            tipo = "entrada" if diff > 0 else "saida"
            qty = abs(diff)
            result = registrar_movimentacao(
                produto_id=produto_id,
                tipo=tipo,
                origem="ajuste_manual",
                quantidade=qty,
                observacao=observacao or "Ajuste manual de inventário",
                usuario_email=usuario_email,
                cur=cur,
            )
            result["alterado"] = True
            return result
