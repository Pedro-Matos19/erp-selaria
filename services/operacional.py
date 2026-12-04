from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from db.connection import get_connection, query_df
from services import auditoria
from services.estoque import registrar_movimentacao
from services.itens import normalizar_itens, proximo_numero, substituir_itens


TIPOS_SERVICO = ["Ajuste", "Conserto", "Reforma", "Outro"]


def listar_ordens(status: str | None = None):
    sql = """
        SELECT o.id, o.numero, o.tipo_servico, o.status, o.data_abertura,
               o.data_finalizacao, o.valor_mao_obra, o.valor_pecas, o.valor_total,
               o.cliente_id, c.nome AS cliente, o.descricao, o.observacoes
        FROM ordens_servico o
        JOIN clientes c ON c.id = o.cliente_id
        WHERE 1=1
    """
    params: list = []
    if status:
        sql += " AND o.status = %s"
        params.append(status)
    sql += " ORDER BY o.data_abertura DESC, o.created_at DESC"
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


def criar_ordem(
    cliente_id: str,
    descricao: str,
    tipo_servico: str = "Ajuste",
    valor_mao_obra: float = 0,
    pecas: list[dict[str, Any]] | None = None,
    observacoes: str = "",
    usuario_email: str = "",
) -> dict:
    if tipo_servico not in TIPOS_SERVICO:
        raise ValueError("Tipo de serviço inválido")
    if not descricao.strip():
        raise ValueError("Descrição obrigatória")
    if float(valor_mao_obra) < 0:
        raise ValueError("Valor de mão de obra inválido")
    normalizados, valor_pecas = normalizar_itens(pecas or [], nome="peça")
    total = float(valor_mao_obra) + valor_pecas

    with get_connection() as conn:
        with conn.cursor() as cur:
            _assert_cliente_ativo(cur, cliente_id)
            if normalizados:
                _assert_produtos_ativos(cur, [p for p, _, _ in normalizados])
            numero = proximo_numero(cur, "ordens_servico", "OS")

            cur.execute(
                """
                INSERT INTO ordens_servico
                    (cliente_id, numero, tipo_servico, descricao, status,
                     valor_mao_obra, valor_pecas, valor_total, observacoes, usuario_email)
                VALUES (%s, %s, %s, %s, 'Aberta', %s, %s, %s, %s, %s)
                RETURNING id, numero
                """,
                (
                    cliente_id, numero, tipo_servico, descricao,
                    valor_mao_obra, valor_pecas, total,
                    observacoes or None, usuario_email or None,
                ),
            )
            ordem_id, numero = cur.fetchone()
            substituir_itens(cur, "ordem_servico_itens", "ordem_id", ordem_id, normalizados)
            auditoria.registrar(
                cur, "ordem_servico", ordem_id, "Aberta", numero, None, "Aberta",
                {"tipo_servico": tipo_servico, "valor_total": total, "pecas": len(normalizados)},
                usuario_email,
            )
            return {
                "id": str(ordem_id),
                "numero": numero,
                "valor_total": total,
            }


def atualizar_ordem(
    ordem_id: str,
    cliente_id: str,
    descricao: str,
    tipo_servico: str = "Ajuste",
    valor_mao_obra: float = 0,
    pecas: list[dict[str, Any]] | None = None,
    observacoes: str = "",
    usuario_email: str = "",
) -> dict:
    """Reescreve todos os dados de uma OS aberta ou em andamento (peças incluídas)."""
    if tipo_servico not in TIPOS_SERVICO:
        raise ValueError("Tipo de serviço inválido")
    if not descricao.strip():
        raise ValueError("Descrição obrigatória")
    if float(valor_mao_obra) < 0:
        raise ValueError("Valor de mão de obra inválido")
    normalizados, valor_pecas = normalizar_itens(pecas or [], nome="peça")
    total = float(valor_mao_obra) + valor_pecas

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT status, numero, valor_total FROM ordens_servico WHERE id = %s FOR UPDATE",
                (ordem_id,),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("OS não encontrada")
            if row[0] not in ("Aberta", "Em_andamento"):
                raise ValueError("Só é possível editar OS aberta ou em andamento")
            _assert_cliente_ativo(cur, cliente_id)
            if normalizados:
                _assert_produtos_ativos(cur, [p for p, _, _ in normalizados])
            cur.execute(
                """
                UPDATE ordens_servico
                SET cliente_id = %s, tipo_servico = %s, descricao = %s,
                    valor_mao_obra = %s, valor_pecas = %s, valor_total = %s,
                    observacoes = %s, updated_at = NOW()
                WHERE id = %s
                """,
                (
                    cliente_id, tipo_servico, descricao.strip(),
                    valor_mao_obra, valor_pecas, total,
                    (observacoes or "").strip() or None, ordem_id,
                ),
            )
            substituir_itens(cur, "ordem_servico_itens", "ordem_id", ordem_id, normalizados)
            auditoria.registrar(
                cur, "ordem_servico", ordem_id, "Editada", row[1], row[0], row[0],
                {"valor_anterior": float(row[2]), "valor_novo": total, "pecas": len(normalizados)},
                usuario_email,
            )
            return {"id": str(ordem_id), "numero": row[1], "valor_total": total}


def iniciar_ordem(ordem_id: str, usuario_email: str = "") -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT status, numero FROM ordens_servico WHERE id = %s FOR UPDATE", (ordem_id,)
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("OS não encontrada")
            if row[0] != "Aberta":
                raise ValueError("Só OS aberta pode iniciar")
            cur.execute(
                "UPDATE ordens_servico SET status = 'Em_andamento', updated_at = NOW() WHERE id = %s",
                (ordem_id,),
            )
            auditoria.registrar(
                cur, "ordem_servico", ordem_id, "Iniciada", row[1], "Aberta", "Em_andamento",
                None, usuario_email,
            )


def finalizar_ordem(ordem_id: str, usuario_email: str = "", dias_vencimento: int = 10) -> dict:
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
            if status not in ("Aberta", "Em_andamento"):
                raise ValueError(f"OS não pode ser finalizada (status={status})")

            cur.execute(
                "SELECT produto_id, quantidade FROM ordem_servico_itens WHERE ordem_id = %s",
                (ordem_id,),
            )
            itens = cur.fetchall()
            # Cliente inativado depois da abertura não impede finalizar: o serviço já foi feito.
            if itens:
                _assert_produtos_ativos(cur, [p for p, _ in itens])
            for produto_id, qty in itens:
                registrar_movimentacao(
                    produto_id=str(produto_id),
                    tipo="Saida",
                    origem="Ordem_servico",
                    quantidade=float(qty),
                    origem_id=str(ordem_id),
                    observacao=f"Consumo {numero}",
                    usuario_email=usuario_email,
                    cur=cur,
                )

            cur.execute(
                """
                UPDATE ordens_servico
                SET status = 'Finalizada', data_finalizacao = CURRENT_DATE, updated_at = NOW()
                WHERE id = %s
                """,
                (ordem_id,),
            )
            auditoria.registrar(
                cur, "ordem_servico", ordem_id, "Finalizada", numero, status, "Finalizada",
                {"valor_total": float(valor_total), "pecas": len(itens)}, usuario_email,
            )

            cr_id = None
            if float(valor_total) > 0:
                venc = date.today() + timedelta(days=dias_vencimento)
                cur.execute(
                    """
                    INSERT INTO contas_receber
                        (cliente_id, ordem_id, descricao, valor, vencimento, status,
                         categoria, usuario_email)
                    VALUES (%s, %s, %s, %s, %s, 'Aberto', 'Serviço', %s)
                    RETURNING id
                    """,
                    (
                        cliente_id, ordem_id,
                        f"Recebimento {numero}", valor_total, venc, usuario_email or None,
                    ),
                )
                cr_id = cur.fetchone()[0]
                auditoria.registrar(
                    cur, "conta_receber", cr_id, "Gerada", numero, None, "Aberto",
                    {"valor": float(valor_total), "vencimento": venc}, usuario_email,
                )
            return {
                "ordem_id": str(ordem_id),
                "numero": numero,
                "conta_receber_id": str(cr_id) if cr_id else None,
                "valor": float(valor_total),
            }


def cancelar_ordem(ordem_id: str, usuario_email: str = "", motivo: str = "") -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT status, numero FROM ordens_servico WHERE id = %s FOR UPDATE", (ordem_id,)
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("OS não encontrada")
            if row[0] in ("Finalizada", "Cancelada"):
                raise ValueError(f"OS {row[0]} não pode ser cancelada")
            cur.execute(
                "UPDATE ordens_servico SET status = 'Cancelada', updated_at = NOW() WHERE id = %s",
                (ordem_id,),
            )
            auditoria.registrar(
                cur, "ordem_servico", ordem_id, "Cancelada", row[1], row[0], "Cancelada",
                {"motivo": motivo.strip()} if motivo.strip() else None, usuario_email,
            )
