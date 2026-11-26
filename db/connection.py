"""Camada de acesso ao PostgreSQL (Supabase)."""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Any, Iterable, Optional

import pandas as pd
import psycopg2
import psycopg2.extras
import streamlit as st


def _database_url() -> str:
    url: Optional[str] = None
    try:
        raw = st.secrets.get("DATABASE_URL")
        if raw:
            url = str(raw)
    except Exception:
        pass

    if not url:
        url = os.environ.get("DATABASE_URL")

    if not url:
        raise RuntimeError(
            "DATABASE_URL não configurada. Defina em .streamlit/secrets.toml, "
            "nos Secrets do Streamlit Cloud, ou na variável de ambiente DATABASE_URL."
        )

    # Supabase exige SSL; URIs copiadas do painel às vezes omitem sslmode.
    if "sslmode=" not in url.lower():
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}sslmode=require"

    return url


@contextmanager
def get_connection():
    conn = psycopg2.connect(_database_url(), connect_timeout=10)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def query_df(sql: str, params: Optional[Iterable[Any]] = None) -> pd.DataFrame:
    with get_connection() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def execute(sql: str, params: Optional[Iterable[Any]] = None) -> int:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.rowcount


def execute_returning(sql: str, params: Optional[Iterable[Any]] = None) -> Any:
    with get_connection() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            row = cur.fetchone()
            return dict(row) if row else None


def execute_many(sql: str, seq_of_params: Iterable[Iterable[Any]]) -> None:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.executemany(sql, list(seq_of_params))
