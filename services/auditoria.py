from __future__ import annotations

import json
from typing import Any, Optional

from db.connection import query_df

ENTIDADES = ("compra", "venda", "ordem_servico", "conta_pagar", "conta_receber")


def registrar(
    cur,
    entidade: str,
    entidade_id: Any,
    acao: str,
    referencia: Optional[str] = None,
    status_anterior: Optional[str] = None,
    status_novo: Optional[str] = None,
    detalhes: Optional[dict[str, Any]] = None,
    usuario_email: str = "",
) -> None:
    if entidade not in ENTIDADES:
        raise ValueError(f"Entidade de histórico inválida: {entidade}")
    cur.execute(
        """
        INSERT INTO historico_eventos
            (entidade, entidade_id, referencia, acao, status_anterior, status_novo,
             detalhes, usuario_email)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            entidade, str(entidade_id), referencia, acao, status_anterior, status_novo,
            json.dumps(detalhes, ensure_ascii=False, default=str) if detalhes else None,
            usuario_email or None,
        ),
    )


def listar(entidade: str, entidade_id: str):
    return query_df(
        """
        SELECT created_at, acao, status_anterior, status_novo, detalhes, usuario_email
        FROM historico_eventos
        WHERE entidade = %s AND entidade_id = %s
        ORDER BY created_at, id
        """,
        (entidade, entidade_id),
    )
