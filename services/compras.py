from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from db.connection import get_connection, query_df
from services import auditoria
from services.estoque import registrar_movimentacao
from services.itens import normalizar_itens, proximo_numero, substituir_itens


def listar_compras(status: str | None = None):
    sql = """
        SELECT c.id, c.numero, c.status, c.data_compra, c.valor_total,
               c.fornecedor_id, f.nome AS fornecedor, c.observacoes, c.created_at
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


def criar_compra(
    fornecedor_id: str,
    itens: list[dict[str, Any]],
    data_compra: date | None = None,
    observacoes: str = "",
    usuario_email: str = "",
) -> dict:
    if not itens:
        raise ValueError("Informe ao menos um item")
    data_compra = data_compra or date.today()
    normalizados, total = normalizar_itens(itens)

    with get_connection() as conn:
        with conn.cursor() as cur:
            _assert_fornecedor_ativo(cur, fornecedor_id)
            _assert_produtos_ativos(cur, [p for p, _, _ in normalizados])
            numero = proximo_numero(cur, "compras", "CP")

            cur.execute(
                """
                INSERT INTO compras
                    (fornecedor_id, numero, status, data_compra, valor_total, observacoes, usuario_email)
                VALUES (%s, %s, 'Rascunho', %s, %s, %s, %s)
                RETURNING id, numero
                """,
                (
                    fornecedor_id, numero, data_compra, total,
                    observacoes or None, usuario_email or None,
                ),
            )
            compra_id, numero = cur.fetchone()
            substituir_itens(cur, "compra_itens", "compra_id", compra_id, normalizados)
            auditoria.registrar(
                cur, "compra", compra_id, "Criada", numero, None, "Rascunho",
                {"valor_total": total, "itens": len(normalizados)}, usuario_email,
            )
            return {"id": str(compra_id), "numero": numero, "valor_total": total}


def atualizar_compra(
    compra_id: str,
    fornecedor_id: str,
    itens: list[dict[str, Any]],
    data_compra: date | None = None,
    observacoes: str = "",
    usuario_email: str = "",
) -> dict:
    """Reescreve fornecedor, data, observações e itens de uma compra em rascunho."""
    if not itens:
        raise ValueError("Informe ao menos um item")
    normalizados, total = normalizar_itens(itens)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT status, numero, valor_total FROM compras WHERE id = %s FOR UPDATE",
                (compra_id,),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("Compra não encontrada")
            if row[0] != "Rascunho":
                raise ValueError("Só é possível editar compras em rascunho")
            _assert_fornecedor_ativo(cur, fornecedor_id)
            _assert_produtos_ativos(cur, [p for p, _, _ in normalizados])
            cur.execute(
                """
                UPDATE compras
                SET fornecedor_id = %s, data_compra = %s, valor_total = %s,
                    observacoes = %s, updated_at = NOW()
                WHERE id = %s
                """,
                (
                    fornecedor_id, data_compra or date.today(), total,
                    (observacoes or "").strip() or None, compra_id,
                ),
            )
            substituir_itens(cur, "compra_itens", "compra_id", compra_id, normalizados)
            auditoria.registrar(
                cur, "compra", compra_id, "Editada", row[1], "Rascunho", "Rascunho",
                {"valor_anterior": float(row[2]), "valor_novo": total, "itens": len(normalizados)},
                usuario_email,
            )
            return {"id": str(compra_id), "numero": row[1], "valor_total": total}


def confirmar_compra(compra_id: str, usuario_email: str = "", dias_vencimento: int = 30) -> dict:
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
            if status != "Rascunho":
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
                    tipo="Entrada",
                    origem="Compra",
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
                "UPDATE compras SET status = 'Confirmada', updated_at = NOW() WHERE id = %s",
                (compra_id,),
            )
            auditoria.registrar(
                cur, "compra", compra_id, "Confirmada", numero, "Rascunho", "Confirmada",
                {"valor_total": float(valor_total), "itens": len(itens)}, usuario_email,
            )

            cp_id = None
            if float(valor_total) > 0:
                venc = (data_compra or date.today()) + timedelta(days=dias_vencimento)
                cur.execute(
                    """
                    INSERT INTO contas_pagar
                        (fornecedor_id, compra_id, descricao, valor, vencimento, status,
                         categoria, usuario_email)
                    VALUES (%s, %s, %s, %s, %s, 'Aberto', 'Compra de mercadoria', %s)
                    RETURNING id
                    """,
                    (
                        fornecedor_id, compra_id,
                        f"Pagamento compra {numero}", valor_total, venc, usuario_email or None,
                    ),
                )
                cp_id = cur.fetchone()[0]
                auditoria.registrar(
                    cur, "conta_pagar", cp_id, "Gerada", f"Compra {numero}", None, "Aberto",
                    {"valor": float(valor_total), "vencimento": venc}, usuario_email,
                )
            return {
                "compra_id": str(compra_id),
                "numero": numero,
                "conta_pagar_id": str(cp_id) if cp_id else None,
                "valor": float(valor_total),
            }


def cancelar_compra(compra_id: str, usuario_email: str = "", motivo: str = "") -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT status, numero FROM compras WHERE id = %s FOR UPDATE", (compra_id,)
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("Compra não encontrada")
            if row[0] != "Rascunho":
                raise ValueError("Só é possível cancelar compras em rascunho")
            cur.execute(
                "UPDATE compras SET status = 'Cancelada', updated_at = NOW() WHERE id = %s",
                (compra_id,),
            )
            auditoria.registrar(
                cur, "compra", compra_id, "Cancelada", row[1], "Rascunho", "Cancelada",
                {"motivo": motivo.strip()} if motivo.strip() else None, usuario_email,
            )
