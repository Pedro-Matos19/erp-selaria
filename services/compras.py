"""Compras: cria rascunho, confirma (estoque + contas a pagar)."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from db.connection import get_connection, query_df
from services.estoque import registrar_movimentacao


def listar_compras(status: str | None = None):
    sql = """
        SELECT c.id, c.numero, c.status, c.data_compra, c.valor_total,
               f.nome AS fornecedor, c.observacoes, c.created_at
        FROM compras c
        JOIN fornecedores f ON f.id = c.fornecedor_id
        WHERE 1=1
    """
    params: list = []
    if status:
        sql += " AND c.status = %s"
        params.append(status)
    sql += " ORDER BY c.data_compra DESC, c.created_at DESC"
    return query_df(sql, params or None)


def _assert_fornecedor_ativo(cur, fornecedor_id: str) -> None:
    cur.execute(
        "SELECT ativo FROM fornecedores WHERE id = %s",
        (fornecedor_id,),
    )
    row = cur.fetchone()
    if not row:
        raise ValueError("Fornecedor não encontrado")
    if not row[0]:
        raise ValueError("Fornecedor inativo")


def _assert_produtos_ativos(cur, produto_ids: list) -> None:
    for produto_id in produto_ids:
        cur.execute("SELECT ativo, nome FROM produtos WHERE id = %s", (produto_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError("Produto não encontrado")
        if not row[0]:
            raise ValueError(f"Produto inativo: {row[1]}")


def itens_compra(compra_id: str):
    return query_df(
        """
        SELECT i.*, p.nome AS produto
        FROM compra_itens i
        JOIN produtos p ON p.id = i.produto_id
        WHERE i.compra_id = %s
        ORDER BY p.nome
        """,
        (compra_id,),
    )


def _proximo_numero(cur) -> str:
    ano = date.today().year
    prefixo = f"CP-{ano}-"
    cur.execute(
        """
        SELECT COALESCE(MAX(CAST(SUBSTRING(numero FROM 9) AS INTEGER)), 0) + 1
        FROM compras
        WHERE numero LIKE %s
        """,
        (prefixo + "%",),
    )
    n = cur.fetchone()[0]
    return f"{prefixo}{n:03d}"


def criar_compra(
    fornecedor_id: str,
    itens: list[dict[str, Any]],
    data_compra: date | None = None,
    observacoes: str = "",
    usuario_email: str = "",
) -> dict:
    """itens: [{produto_id, quantidade, preco_unitario}]"""
    if not itens:
        raise ValueError("Informe ao menos um item")
    data_compra = data_compra or date.today()

    normalizados: list[tuple[Any, float, float]] = []
    total = 0.0
    for it in itens:
        qty = float(it["quantidade"])
        preco = float(it["preco_unitario"])
        if qty <= 0:
            raise ValueError("Quantidade inválida")
        if preco < 0:
            raise ValueError("Preço unitário inválido")
        if not it.get("produto_id"):
            raise ValueError("Produto obrigatório em cada item")
        normalizados.append((it["produto_id"], qty, preco))
        total += qty * preco

    with get_connection() as conn:
        with conn.cursor() as cur:
            _assert_fornecedor_ativo(cur, fornecedor_id)
            _assert_produtos_ativos(cur, [p for p, _, _ in normalizados])
            numero = _proximo_numero(cur)

            cur.execute(
                """
                INSERT INTO compras
                    (fornecedor_id, numero, status, data_compra, valor_total, observacoes, usuario_email)
                VALUES (%s, %s, 'rascunho', %s, %s, %s, %s)
                RETURNING id, numero
                """,
                (
                    fornecedor_id, numero, data_compra, total,
                    observacoes or None, usuario_email or None,
                ),
            )
            compra_id, numero = cur.fetchone()

            for produto_id, qty, preco in normalizados:
                cur.execute(
                    """
                    INSERT INTO compra_itens
                        (compra_id, produto_id, quantidade, preco_unitario, subtotal)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (compra_id, produto_id, qty, preco, qty * preco),
                )

            return {"id": str(compra_id), "numero": numero, "valor_total": total}


def confirmar_compra(compra_id: str, usuario_email: str = "", dias_vencimento: int = 30) -> dict:
    """Confirma compra: entrada de estoque + conta a pagar."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, fornecedor_id, status, valor_total, numero, data_compra "
                "FROM compras WHERE id = %s FOR UPDATE",
                (compra_id,),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("Compra não encontrada")
            _, fornecedor_id, status, valor_total, numero, data_compra = row
            if status != "rascunho":
                raise ValueError(f"Compra não está em rascunho (status={status})")

            cur.execute(
                "SELECT produto_id, quantidade, preco_unitario FROM compra_itens WHERE compra_id = %s",
                (compra_id,),
            )
            itens = cur.fetchall()
            if not itens:
                raise ValueError("Compra sem itens")

            _assert_fornecedor_ativo(cur, str(fornecedor_id))
            _assert_produtos_ativos(cur, [p for p, _, _ in itens])

            for produto_id, qty, preco in itens:
                registrar_movimentacao(
                    produto_id=str(produto_id),
                    tipo="entrada",
                    origem="compra",
                    quantidade=float(qty),
                    origem_id=str(compra_id),
                    observacao=f"Entrada compra {numero}",
                    usuario_email=usuario_email,
                    cur=cur,
                )
                cur.execute(
                    "UPDATE produtos SET preco_custo = %s, updated_at = NOW() WHERE id = %s",
                    (preco, produto_id),
                )

            cur.execute(
                "UPDATE compras SET status = 'confirmada', updated_at = NOW() WHERE id = %s",
                (compra_id,),
            )

            venc = (data_compra or date.today()) + timedelta(days=dias_vencimento)
            cur.execute(
                """
                INSERT INTO contas_pagar
                    (fornecedor_id, compra_id, descricao, valor, vencimento, status)
                VALUES (%s, %s, %s, %s, %s, 'aberto')
                RETURNING id
                """,
                (
                    fornecedor_id, compra_id,
                    f"Pagamento compra {numero}", valor_total, venc,
                ),
            )
            cp_id = cur.fetchone()[0]
            return {
                "compra_id": str(compra_id),
                "numero": numero,
                "conta_pagar_id": str(cp_id),
                "valor": float(valor_total),
            }


def cancelar_compra(compra_id: str) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT status FROM compras WHERE id = %s FOR UPDATE", (compra_id,))
            row = cur.fetchone()
            if not row:
                raise ValueError("Compra não encontrada")
            if row[0] != "rascunho":
                raise ValueError("Só é possível cancelar compras em rascunho")
            cur.execute(
                "UPDATE compras SET status = 'cancelada', updated_at = NOW() WHERE id = %s",
                (compra_id,),
            )
