from __future__ import annotations

from datetime import date
from typing import Any


def proximo_numero(cur, tabela: str, sigla: str) -> str:
    """Próximo número do ano (ex.: VD-2026-007).

    A trava transacional serializa quem está numerando a mesma série, evitando que
    dois cadastros simultâneos peguem o mesmo número (UNIQUE em `numero`).
    """
    prefixo = f"{sigla}-{date.today().year}-"
    cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (prefixo,))
    cur.execute(
        f"""
        SELECT COALESCE(MAX(CAST(SUBSTRING(numero FROM %s) AS INTEGER)), 0) + 1
        FROM {tabela}
        WHERE numero LIKE %s
        """,
        (len(prefixo) + 1, prefixo + "%"),
    )
    n = cur.fetchone()[0]
    return f"{prefixo}{n:03d}"


def normalizar_itens(
    itens: list[dict[str, Any]], nome: str = "item"
) -> tuple[list[tuple[Any, float, float]], float]:
    """Valida itens (produto, quantidade, preço) e devolve tuplas + total."""
    normalizados: list[tuple[Any, float, float]] = []
    total = 0.0
    for it in itens:
        qty = float(it["quantidade"])
        preco = float(it["preco_unitario"])
        if qty <= 0:
            raise ValueError(f"Quantidade de {nome} inválida")
        if preco < 0:
            raise ValueError(f"Preço unitário de {nome} inválido")
        if not it.get("produto_id"):
            raise ValueError(f"Produto obrigatório em cada {nome}")
        normalizados.append((it["produto_id"], qty, preco))
        total += qty * preco
    return normalizados, total


def substituir_itens(cur, tabela: str, fk: str, registro_id: str, normalizados) -> None:
    """Apaga os itens do registro e grava a nova lista."""
    cur.execute(f"DELETE FROM {tabela} WHERE {fk} = %s", (registro_id,))
    for produto_id, qty, preco in normalizados:
        cur.execute(
            f"""
            INSERT INTO {tabela} ({fk}, produto_id, quantidade, preco_unitario, subtotal)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (registro_id, produto_id, qty, preco, qty * preco),
        )
