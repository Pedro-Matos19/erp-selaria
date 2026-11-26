"""Ordens de serviço: ajuste/conserto de selas e arreios."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from db.connection import get_connection, query_df
from services.estoque import registrar_movimentacao


TIPOS_SERVICO = ["ajuste", "conserto", "reforma", "outro"]


def listar_ordens():
    return query_df(
        """
        SELECT o.id, o.numero, o.tipo_servico, o.status, o.data_abertura,
               o.data_finalizacao, o.valor_mao_obra, o.valor_pecas, o.valor_total,
               c.nome AS cliente, o.descricao
        FROM ordens_servico o
        JOIN clientes c ON c.id = o.cliente_id
        ORDER BY o.data_abertura DESC, o.created_at DESC
        """
    )


def itens_ordem(ordem_id: str):
    return query_df(
        """
        SELECT i.*, p.nome AS produto
        FROM ordem_servico_itens i
        JOIN produtos p ON p.id = i.produto_id
        WHERE i.ordem_id = %s
        ORDER BY p.nome
        """,
        (ordem_id,),
    )


def _proximo_numero(cur) -> str:
    cur.execute(
        """
        SELECT COALESCE(MAX(CAST(SUBSTRING(numero FROM 9) AS INTEGER)), 0) + 1
        FROM ordens_servico
        WHERE numero LIKE 'OS-%'
        """
    )
    n = cur.fetchone()[0]
    return f"OS-{date.today().year}-{n:03d}"


def criar_ordem(
    cliente_id: str,
    descricao: str,
    tipo_servico: str = "ajuste",
    valor_mao_obra: float = 0,
    pecas: list[dict[str, Any]] | None = None,
    observacoes: str = "",
    usuario_email: str = "",
) -> dict:
    if tipo_servico not in TIPOS_SERVICO:
        raise ValueError("Tipo de serviço inválido")
    if not descricao.strip():
        raise ValueError("Descrição obrigatória")
    pecas = pecas or []

    with get_connection() as conn:
        with conn.cursor() as cur:
            numero = _proximo_numero(cur)
            valor_pecas = 0.0
            for it in pecas:
                valor_pecas += float(it["quantidade"]) * float(it["preco_unitario"])
            total = float(valor_mao_obra) + valor_pecas

            cur.execute(
                """
                INSERT INTO ordens_servico
                    (cliente_id, numero, tipo_servico, descricao, status,
                     valor_mao_obra, valor_pecas, valor_total, observacoes, usuario_email)
                VALUES (%s, %s, %s, %s, 'aberta', %s, %s, %s, %s, %s)
                RETURNING id, numero
                """,
                (
                    cliente_id, numero, tipo_servico, descricao,
                    valor_mao_obra, valor_pecas, total,
                    observacoes or None, usuario_email or None,
                ),
            )
            ordem_id, numero = cur.fetchone()

            for it in pecas:
                qty = float(it["quantidade"])
                preco = float(it["preco_unitario"])
                cur.execute(
                    """
                    INSERT INTO ordem_servico_itens
                        (ordem_id, produto_id, quantidade, preco_unitario, subtotal)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (ordem_id, it["produto_id"], qty, preco, qty * preco),
                )

            return {
                "id": str(ordem_id),
                "numero": numero,
                "valor_total": total,
            }


def iniciar_ordem(ordem_id: str) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT status FROM ordens_servico WHERE id = %s FOR UPDATE", (ordem_id,))
            row = cur.fetchone()
            if not row:
                raise ValueError("OS não encontrada")
            if row[0] != "aberta":
                raise ValueError("Só OS aberta pode iniciar")
            cur.execute(
                "UPDATE ordens_servico SET status = 'em_andamento', updated_at = NOW() WHERE id = %s",
                (ordem_id,),
            )


def finalizar_ordem(ordem_id: str, usuario_email: str = "", dias_vencimento: int = 10) -> dict:
    """Finaliza OS: consome peças do estoque e gera conta a receber."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, cliente_id, status, valor_total, numero
                FROM ordens_servico WHERE id = %s FOR UPDATE
                """,
                (ordem_id,),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("OS não encontrada")
            _, cliente_id, status, valor_total, numero = row
            if status not in ("aberta", "em_andamento"):
                raise ValueError(f"OS não pode ser finalizada (status={status})")

            cur.execute(
                "SELECT produto_id, quantidade FROM ordem_servico_itens WHERE ordem_id = %s",
                (ordem_id,),
            )
            itens = cur.fetchall()
            for produto_id, qty in itens:
                registrar_movimentacao(
                    produto_id=str(produto_id),
                    tipo="saida",
                    origem="ordem_servico",
                    quantidade=float(qty),
                    origem_id=str(ordem_id),
                    observacao=f"Consumo {numero}",
                    usuario_email=usuario_email,
                    cur=cur,
                )

            cur.execute(
                """
                UPDATE ordens_servico
                SET status = 'finalizada', data_finalizacao = CURRENT_DATE, updated_at = NOW()
                WHERE id = %s
                """,
                (ordem_id,),
            )

            venc = date.today() + timedelta(days=dias_vencimento)
            cur.execute(
                """
                INSERT INTO contas_receber
                    (cliente_id, ordem_id, descricao, valor, vencimento, status)
                VALUES (%s, %s, %s, %s, %s, 'aberto')
                RETURNING id
                """,
                (
                    cliente_id, ordem_id,
                    f"Recebimento {numero}", valor_total, venc,
                ),
            )
            cr_id = cur.fetchone()[0]
            return {
                "ordem_id": str(ordem_id),
                "numero": numero,
                "conta_receber_id": str(cr_id),
                "valor": float(valor_total),
            }


def cancelar_ordem(ordem_id: str) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT status FROM ordens_servico WHERE id = %s FOR UPDATE", (ordem_id,))
            row = cur.fetchone()
            if not row:
                raise ValueError("OS não encontrada")
            if row[0] == "finalizada":
                raise ValueError("OS finalizada não pode ser cancelada")
            cur.execute(
                "UPDATE ordens_servico SET status = 'cancelada', updated_at = NOW() WHERE id = %s",
                (ordem_id,),
            )
