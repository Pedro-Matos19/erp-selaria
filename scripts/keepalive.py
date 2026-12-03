from __future__ import annotations

import os
import sys
from pathlib import Path

import psycopg2


def database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        secrets = Path(__file__).resolve().parent.parent / ".streamlit" / "secrets.toml"
        if secrets.exists():
            import tomllib

            url = tomllib.loads(secrets.read_text(encoding="utf-8")).get("DATABASE_URL")
    url = (url or "").strip().strip("\"'").strip()
    if not url:
        sys.exit("DATABASE_URL não configurada (variável de ambiente ou .streamlit/secrets.toml).")
    if not url.startswith(("postgresql://", "postgres://")):
        sys.exit("DATABASE_URL deve começar com 'postgresql://' (confira o secret no GitHub).")
    if "sslmode="not in url.lower():
        url += ("&" if "?" in url else "?") + "sslmode=require"
    return url


def main() -> None:
    conn = psycopg2.connect(database_url(), connect_timeout=15)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT now()")
            (agora,) = cur.fetchone()
    finally:
        conn.close()
    print(f"Supabase ativo — consulta executada em {agora:%Y-%m-%d %H:%M:%S %Z}.")


if __name__ == "__main__":
    main()
