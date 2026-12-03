from __future__ import annotations

from typing import Any, Optional

from db.connection import execute, execute_returning, query_df


ENDERECO_CAMPOS = ("cep", "logradouro", "numero", "complemento", "bairro", "cidade", "estado")
_PESSOA_CAMPOS = ("nome", "documento", "telefone", "email") + ENDERECO_CAMPOS


def _limpar(valor: Any) -> Any:
    if isinstance(valor, str):
        valor = valor.strip()
        return valor or None
    return valor


def _normalizar_pessoa(dados: dict[str, Any]) -> dict[str, Any]:
    cols = {k: _limpar(v) for k, v in dados.items() if k in _PESSOA_CAMPOS or k == "ativo"}
    if cols.get("estado"):
        cols["estado"] = str(cols["estado"]).upper()
    return cols


def _inserir_pessoa(tabela: str, nome: str, **dados: Any) -> dict:
    cols = _normalizar_pessoa({**dados, "nome": nome})
    nomes = ", ".join(cols)
    marcadores = ", ".join(["%s"] * len(cols))
    return execute_returning(
        f"INSERT INTO {tabela} ({nomes}) VALUES ({marcadores}) RETURNING *",
        list(cols.values()),
    )


def _atualizar_pessoa(tabela: str, registro_id: str, **fields: Any) -> None:
    cols = _normalizar_pessoa(fields)
    if not cols:
        return
    sets = ", ".join(f"{k} = %s" for k in cols)
    params = list(cols.values()) + [registro_id]
    execute(
        f"UPDATE {tabela} SET {sets}, updated_at = NOW() WHERE id = %s",
        params,
    )


def listar_clientes(apenas_ativos: bool = True):
    sql = "SELECT * FROM clientes"
    if apenas_ativos:
        sql += " WHERE ativo = TRUE"
    sql += " ORDER BY nome"
    return query_df(sql)


def criar_cliente(nome: str, **dados: Any) -> dict:
    return _inserir_pessoa("clientes", nome, **dados)


def atualizar_cliente(cliente_id: str, **fields: Any) -> None:
    _atualizar_pessoa("clientes", cliente_id, **fields)


def inativar_cliente(cliente_id: str) -> None:
    atualizar_cliente(cliente_id, ativo=False)


def listar_fornecedores(apenas_ativos: bool = True):
    sql = "SELECT * FROM fornecedores"
    if apenas_ativos:
        sql += " WHERE ativo = TRUE"
    sql += " ORDER BY nome"
    return query_df(sql)


def criar_fornecedor(nome: str, **dados: Any) -> dict:
    return _inserir_pessoa("fornecedores", nome, **dados)


def atualizar_fornecedor(fornecedor_id: str, **fields: Any) -> None:
    _atualizar_pessoa("fornecedores", fornecedor_id, **fields)


def inativar_fornecedor(fornecedor_id: str) -> None:
    atualizar_fornecedor(fornecedor_id, ativo=False)


CATEGORIAS = [
    "Espora", "Sela", "Conjunto", "Forro", "Ferragem", "Loro", "Luva", "Cabecada"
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
    preco_atacado: float = 0,
    preco_revenda: float = 0,
    estoque_atual: float = 0,
    estoque_minimo: float = 0,
) -> dict:
    if categoria not in CATEGORIAS:
        raise ValueError(f"Categoria inválida: {categoria}")
    return execute_returning(
        """
        INSERT INTO produtos
            (nome, categoria, descricao, unidade, preco_custo, preco_atacado,
             preco_revenda, estoque_atual, estoque_minimo)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING *
        """,
        (
            nome, categoria, descricao or None, unidade,
            preco_custo, preco_atacado, preco_revenda, estoque_atual, estoque_minimo,
        ),
    )


def atualizar_produto(produto_id: str, **fields: Any) -> None:
    allowed = {
        "nome", "categoria", "descricao", "unidade",
        "preco_custo", "preco_atacado", "preco_revenda", "estoque_minimo", "ativo",
        "foto_path",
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
