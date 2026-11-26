"""CRUD de clientes, fornecedores e produtos."""

from __future__ import annotations

from typing import Any, Optional

from db.connection import execute, execute_returning, query_df


# ---------- Clientes ----------

def listar_clientes(apenas_ativos: bool = True):
    sql = "SELECT * FROM clientes"
    if apenas_ativos:
        sql += " WHERE ativo = TRUE"
    sql += " ORDER BY nome"
    return query_df(sql)


def criar_cliente(nome: str, documento: str = "", telefone: str = "",
                  email: str = "", endereco: str = "") -> dict:
    return execute_returning(
        """
        INSERT INTO clientes (nome, documento, telefone, email, endereco)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING *
        """,
        (nome, documento or None, telefone or None, email or None, endereco or None),
    )


def atualizar_cliente(cliente_id: str, **fields: Any) -> None:
    allowed = {"nome", "documento", "telefone", "email", "endereco", "ativo"}
    cols = {k: v for k, v in fields.items() if k in allowed}
    if not cols:
        return
    sets = ", ".join(f"{k} = %s" for k in cols)
    params = list(cols.values()) + [cliente_id]
    execute(
        f"UPDATE clientes SET {sets}, updated_at = NOW() WHERE id = %s",
        params,
    )


def inativar_cliente(cliente_id: str) -> None:
    atualizar_cliente(cliente_id, ativo=False)


# ---------- Fornecedores ----------

def listar_fornecedores(apenas_ativos: bool = True):
    sql = "SELECT * FROM fornecedores"
    if apenas_ativos:
        sql += " WHERE ativo = TRUE"
    sql += " ORDER BY nome"
    return query_df(sql)


def criar_fornecedor(nome: str, documento: str = "", telefone: str = "",
                     email: str = "", endereco: str = "") -> dict:
    return execute_returning(
        """
        INSERT INTO fornecedores (nome, documento, telefone, email, endereco)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING *
        """,
        (nome, documento or None, telefone or None, email or None, endereco or None),
    )


def atualizar_fornecedor(fornecedor_id: str, **fields: Any) -> None:
    allowed = {"nome", "documento", "telefone", "email", "endereco", "ativo"}
    cols = {k: v for k, v in fields.items() if k in allowed}
    if not cols:
        return
    sets = ", ".join(f"{k} = %s" for k in cols)
    params = list(cols.values()) + [fornecedor_id]
    execute(
        f"UPDATE fornecedores SET {sets}, updated_at = NOW() WHERE id = %s",
        params,
    )


def inativar_fornecedor(fornecedor_id: str) -> None:
    atualizar_fornecedor(fornecedor_id, ativo=False)


# ---------- Produtos ----------

CATEGORIAS = [
    "sela", "freio", "estribo", "cabecada", "manta", "acessorio", "peca_reparo"
]


def listar_produtos(apenas_ativos: bool = True, categoria: Optional[str] = None):
    sql = "SELECT * FROM produtos WHERE 1=1"
    params: list[Any] = []
    if apenas_ativos:
        sql += " AND ativo = TRUE"
    if categoria:
        sql += " AND categoria = %s"
        params.append(categoria)
    sql += " ORDER BY nome"
    return query_df(sql, params or None)


def criar_produto(
    nome: str,
    categoria: str,
    descricao: str = "",
    unidade: str = "UN",
    preco_custo: float = 0,
    preco_venda: float = 0,
    estoque_atual: float = 0,
    estoque_minimo: float = 0,
) -> dict:
    if categoria not in CATEGORIAS:
        raise ValueError(f"Categoria inválida: {categoria}")
    return execute_returning(
        """
        INSERT INTO produtos
            (nome, categoria, descricao, unidade, preco_custo, preco_venda,
             estoque_atual, estoque_minimo)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING *
        """,
        (
            nome, categoria, descricao or None, unidade,
            preco_custo, preco_venda, estoque_atual, estoque_minimo,
        ),
    )


def atualizar_produto(produto_id: str, **fields: Any) -> None:
    allowed = {
        "nome", "categoria", "descricao", "unidade",
        "preco_custo", "preco_venda", "estoque_minimo", "ativo",
    }
    cols = {k: v for k, v in fields.items() if k in allowed}
    if not cols:
        return
    if "categoria" in cols and cols["categoria"] not in CATEGORIAS:
        raise ValueError("Categoria inválida")
    sets = ", ".join(f"{k} = %s" for k in cols)
    params = list(cols.values()) + [produto_id]
    execute(
        f"UPDATE produtos SET {sets}, updated_at = NOW() WHERE id = %s",
        params,
    )


def inativar_produto(produto_id: str) -> None:
    atualizar_produto(produto_id, ativo=False)


def obter_produto(produto_id: str) -> Optional[dict]:
    df = query_df("SELECT * FROM produtos WHERE id = %s", (produto_id,))
    if df.empty:
        return None
    return df.iloc[0].to_dict()
