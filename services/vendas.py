from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from db.connection import get_connection, query_df
from services import auditoria
from services.estoque import registrar_movimentacao
from services.itens import normalizar_itens, proximo_numero, substituir_itens

TIPOS_VENDA = ["Atacado", "Revenda"]


def listar_vendas(status: str | None = None):
    sql = """
        SELECT v.id, v.numero, v.tipo_venda, v.status, v.data_venda, v.valor_total,
               v.cliente_id, c.nome AS cliente, v.observacoes, v.created_at
        FROM vendas v
        JOIN clientes c ON c.id = v.cliente_id
        WHERE 1=1
    """
    params: list = []
    if status:
        sql += " AND v.status = %s"
        params.append(status)
    sql += " ORDER BY v.data_venda DESC, v.created_at DESC"
    return query_df(sql, params or None)


def _assert_cliente_ativo(cur, cliente_id: str) -> None:
    cur.execute("SELECT ativo FROM clientes WHERE id = %s", (cliente_id,))
    row = cur.fetchone()
    if not row:
        raise ValueError("Cliente não encontrado")
    if not row[0]:
        raise ValueError("Cliente inativo")


def _assert_produtos_ativos(cur, produto_ids: list) -> None:
    for produto_id in produto_ids:
        cur.execute("SELECT ativo, nome FROM produtos WHERE id = %s", (produto_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError("Produto não encontrado")
        if not row[0]:
            raise ValueError(f"Produto inativo: {row[1]}")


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


def criar_venda(
    cliente_id: str,
    itens: list[dict[str, Any]],
    tipo_venda: str = "Revenda",
    data_venda: date | None = None,
    observacoes: str = "",
    usuario_email: str = "",
) -> dict:
    if not itens:
        raise ValueError("Informe ao menos um item")
    if tipo_venda not in TIPOS_VENDA:
        raise ValueError(f"Tipo de venda inválido: {tipo_venda}")
    data_venda = data_venda or date.today()
    normalizados, total = normalizar_itens(itens)

    with get_connection() as conn:
        with conn.cursor() as cur:
            _assert_cliente_ativo(cur, cliente_id)
            _assert_produtos_ativos(cur, [p for p, _, _ in normalizados])
            numero = proximo_numero(cur, "vendas", "VD")

            cur.execute(
                """
                INSERT INTO vendas
                    (cliente_id, numero, tipo_venda, status, data_venda, valor_total,
                     observacoes, usuario_email)
                VALUES (%s, %s, %s, 'Rascunho', %s, %s, %s, %s)
                RETURNING id, numero
                """,
                (
                    cliente_id, numero, tipo_venda, data_venda, total,
                    observacoes or None, usuario_email or None,
                ),
            )
            venda_id, numero = cur.fetchone()
            substituir_itens(cur, "venda_itens", "venda_id", venda_id, normalizados)
            auditoria.registrar(
                cur, "venda", venda_id, "Orçamento criado", numero, None, "Rascunho",
                {"valor_total": total, "itens": len(normalizados), "tipo_venda": tipo_venda},
                usuario_email,
            )
            return {"id": str(venda_id), "numero": numero, "valor_total": total}


def atualizar_venda(
    venda_id: str,
    cliente_id: str,
    itens: list[dict[str, Any]],
    tipo_venda: str = "Revenda",
    data_venda: date | None = None,
    observacoes: str = "",
    usuario_email: str = "",
) -> dict:
    """Reescreve cliente, tipo, data, observações e itens de uma venda em rascunho."""
    if not itens:
        raise ValueError("Informe ao menos um item")
    if tipo_venda not in TIPOS_VENDA:
        raise ValueError(f"Tipo de venda inválido: {tipo_venda}")
    normalizados, total = normalizar_itens(itens)

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT status, numero, valor_total FROM vendas WHERE id = %s FOR UPDATE",
                (venda_id,),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("Venda não encontrada")
            if row[0] != "Rascunho":
                raise ValueError("Só é possível editar vendas em rascunho")
            _assert_cliente_ativo(cur, cliente_id)
            _assert_produtos_ativos(cur, [p for p, _, _ in normalizados])
            cur.execute(
                """
                UPDATE vendas
                SET cliente_id = %s, tipo_venda = %s, data_venda = %s, valor_total = %s,
                    observacoes = %s, updated_at = NOW()
                WHERE id = %s
                """,
                (
                    cliente_id, tipo_venda, data_venda or date.today(), total,
                    (observacoes or "").strip() or None, venda_id,
                ),
            )
            substituir_itens(cur, "venda_itens", "venda_id", venda_id, normalizados)
            auditoria.registrar(
                cur, "venda", venda_id, "Orçamento editado", row[1], "Rascunho", "Rascunho",
                {"valor_anterior": float(row[2]), "valor_novo": total, "itens": len(normalizados)},
                usuario_email,
            )
            return {"id": str(venda_id), "numero": row[1], "valor_total": total}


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
            if status != "Rascunho":
                raise ValueError(f"Venda não está em rascunho (status={status})")

            cur.execute(
                "SELECT produto_id, quantidade FROM venda_itens WHERE venda_id = %s",
                (venda_id,),
            )
            itens = cur.fetchall()
            if not itens:
                raise ValueError("Venda sem itens")

            _assert_cliente_ativo(cur, str(cliente_id))
            _assert_produtos_ativos(cur, [p for p, _ in itens])

            for produto_id, qty in itens:
                registrar_movimentacao(
                    produto_id=str(produto_id),
                    tipo="Saida",
                    origem="Venda",
                    quantidade=float(qty),
                    origem_id=str(venda_id),
                    observacao=f"Saída venda {numero}",
                    usuario_email=usuario_email,
                    cur=cur,
                )

            cur.execute(
                "UPDATE vendas SET status = 'Confirmada', updated_at = NOW() WHERE id = %s",
                (venda_id,),
            )
            auditoria.registrar(
                cur, "venda", venda_id, "Confirmada", numero, "Rascunho", "Confirmada",
                {"valor_total": float(valor_total), "itens": len(itens)}, usuario_email,
            )

            cr_id = None
            if float(valor_total) > 0:
                venc = (data_venda or date.today()) + timedelta(days=dias_vencimento)
                cur.execute(
                    """
                    INSERT INTO contas_receber
                        (cliente_id, venda_id, descricao, valor, vencimento, status,
                         categoria, usuario_email)
                    VALUES (%s, %s, %s, %s, %s, 'Aberto', 'Venda', %s)
                    RETURNING id
                    """,
                    (
                        cliente_id, venda_id,
                        f"Recebimento venda {numero}", valor_total, venc, usuario_email or None,
                    ),
                )
                cr_id = cur.fetchone()[0]
                auditoria.registrar(
                    cur, "conta_receber", cr_id, "Gerada", f"Venda {numero}", None, "Aberto",
                    {"valor": float(valor_total), "vencimento": venc}, usuario_email,
                )
            return {
                "venda_id": str(venda_id),
                "numero": numero,
                "conta_receber_id": str(cr_id) if cr_id else None,
                "valor": float(valor_total),
            }


def cancelar_venda(venda_id: str, usuario_email: str = "", motivo: str = "") -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT status, numero FROM vendas WHERE id = %s FOR UPDATE", (venda_id,)
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("Venda não encontrada")
            if row[0] != "Rascunho":
                raise ValueError("Só é possível cancelar vendas em orçamento (rascunho)")
            cur.execute(
                "UPDATE vendas SET status = 'Cancelada', updated_at = NOW() WHERE id = %s",
                (venda_id,),
            )
            auditoria.registrar(
                cur, "venda", venda_id, "Cancelada", row[1], "Rascunho", "Cancelada",
                {"motivo": motivo.strip()} if motivo.strip() else None, usuario_email,
            )
