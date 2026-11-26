"""Vendas: rascunho, confirmação com baixa de estoque + contas a receber."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from db.connection import get_connection, query_df
from services.estoque import registrar_movimentacao


def listar_vendas():
    return query_df(
        """
        SELECT v.id, v.numero, v.status, v.data_venda, v.valor_total,
               c.nome AS cliente, v.observacoes, v.created_at
        FROM vendas v
        JOIN clientes c ON c.id = v.cliente_id
        ORDER BY v.data_venda DESC, v.created_at DESC
        """
    )


def itens_venda(venda_id: str):
    return query_df(
        """
        SELECT i.*, p.nome AS produto
        FROM venda_itens i
        JOIN produtos p ON p.id = i.produto_id
        WHERE i.venda_id = %s
        ORDER BY p.nome
        """,
        (venda_id,),
    )


def _proximo_numero(cur) -> str:
    cur.execute(
        """
        SELECT COALESCE(MAX(CAST(SUBSTRING(numero FROM 9) AS INTEGER)), 0) + 1
        FROM vendas
        WHERE numero LIKE 'VD-%'
        """
    )
    n = cur.fetchone()[0]
    return f"VD-{date.today().year}-{n:03d}"


def criar_venda(
    cliente_id: str,
    itens: list[dict[str, Any]],
    data_venda: date | None = None,
    observacoes: str = "",
    usuario_email: str = "",
) -> dict:
    if not itens:
        raise ValueError("Informe ao menos um item")
    data_venda = data_venda or date.today()

    with get_connection() as conn:
        with conn.cursor() as cur:
            numero = _proximo_numero(cur)
            total = 0.0
            for it in itens:
                total += float(it["quantidade"]) * float(it["preco_unitario"])

            cur.execute(
                """
                INSERT INTO vendas
                    (cliente_id, numero, status, data_venda, valor_total, observacoes, usuario_email)
                VALUES (%s, %s, 'rascunho', %s, %s, %s, %s)
                RETURNING id, numero
                """,
                (
                    cliente_id, numero, data_venda, total,
                    observacoes or None, usuario_email or None,
                ),
            )
            venda_id, numero = cur.fetchone()

            for it in itens:
                qty = float(it["quantidade"])
                preco = float(it["preco_unitario"])
                if qty <= 0:
                    raise ValueError("Quantidade inválida")
                cur.execute(
                    """
                    INSERT INTO venda_itens
                        (venda_id, produto_id, quantidade, preco_unitario, subtotal)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (venda_id, it["produto_id"], qty, preco, qty * preco),
                )

            return {"id": str(venda_id), "numero": numero, "valor_total": total}


def confirmar_venda(venda_id: str, usuario_email: str = "", dias_vencimento: int = 15) -> dict:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, cliente_id, status, valor_total, numero, data_venda "
                "FROM vendas WHERE id = %s FOR UPDATE",
                (venda_id,),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("Venda não encontrada")
            _, cliente_id, status, valor_total, numero, data_venda = row
            if status != "rascunho":
                raise ValueError(f"Venda não está em rascunho (status={status})")

            cur.execute(
                "SELECT produto_id, quantidade FROM venda_itens WHERE venda_id = %s",
                (venda_id,),
            )
            itens = cur.fetchall()
            if not itens:
                raise ValueError("Venda sem itens")

            for produto_id, qty in itens:
                registrar_movimentacao(
                    produto_id=str(produto_id),
                    tipo="saida",
                    origem="venda",
                    quantidade=float(qty),
                    origem_id=str(venda_id),
                    observacao=f"Saída venda {numero}",
                    usuario_email=usuario_email,
                    cur=cur,
                )

            cur.execute(
                "UPDATE vendas SET status = 'confirmada', updated_at = NOW() WHERE id = %s",
                (venda_id,),
            )

            venc = (data_venda or date.today()) + timedelta(days=dias_vencimento)
            cur.execute(
                """
                INSERT INTO contas_receber
                    (cliente_id, venda_id, descricao, valor, vencimento, status)
                VALUES (%s, %s, %s, %s, %s, 'aberto')
                RETURNING id
                """,
                (
                    cliente_id, venda_id,
                    f"Recebimento venda {numero}", valor_total, venc,
                ),
            )
            cr_id = cur.fetchone()[0]
            return {
                "venda_id": str(venda_id),
                "numero": numero,
                "conta_receber_id": str(cr_id),
                "valor": float(valor_total),
            }


def cancelar_venda(venda_id: str) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT status FROM vendas WHERE id = %s FOR UPDATE", (venda_id,))
            row = cur.fetchone()
            if not row:
                raise ValueError("Venda não encontrada")
            if row[0] != "rascunho":
                raise ValueError("Só é possível cancelar vendas em rascunho")
            cur.execute(
                "UPDATE vendas SET status = 'cancelada', updated_at = NOW() WHERE id = %s",
                (venda_id,),
            )
