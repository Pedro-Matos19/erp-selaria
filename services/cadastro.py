from __future__ import annotations

from typing import Any, Optional

from db.connection import execute, execute_returning, get_connection, query_df
from services import estoque, validacao


ENDERECO_CAMPOS = ("cep", "logradouro", "numero", "complemento", "bairro", "cidade", "estado")
_PESSOA_CAMPOS = ("nome", "documento", "telefone", "email") + ENDERECO_CAMPOS


def _limpar(valor: Any) -> Any:
    if isinstance(valor, str):
        valor = valor.strip()
        return valor or None
    return valor


_VALIDADORES = {
    "documento": validacao.validar_documento,
    "telefone": validacao.validar_telefone,
    "email": validacao.validar_email,
    "cep": validacao.validar_cep,
}


class DadosInvalidos(ValueError):
    """Um ou mais campos inválidos; `erros` mapeia campo -> mensagem."""

    def __init__(self, erros: dict[str, str]):
        self.erros = erros
        super().__init__(" ".join(erros.values()))


def validar_pessoa(
    dados: dict[str, Any], anterior: Optional[dict[str, Any]] = None
) -> dict[str, Any]:
    """Valida e formata documento, telefone, e-mail e CEP.

    Campos iguais ao valor já gravado (`anterior`) passam sem validar, para que
    cadastros antigos com dados fora do padrão continuem editáveis.
    """
    saida = dict(dados)
    erros: dict[str, str] = {}
    if "nome" in dados and not str(dados.get("nome") or "").strip():
        erros["nome"] = "Informe o nome."
    for campo, validar in _VALIDADORES.items():
        if campo not in dados:
            continue
        bruto = str(dados.get(campo) or "").strip()
        if anterior is not None and bruto == str(anterior.get(campo) or "").strip():
            continue
        try:
            saida[campo] = validar(bruto)
        except ValueError as e:
            erros[campo] = str(e)
    if erros:
        raise DadosInvalidos(erros)
    return saida


def documento_em_uso(tabela: str, documento: str, ignorar_id: Optional[str] = None) -> Optional[str]:
    """Nome de quem já usa o CPF/CNPJ na tabela, ou None."""
    chave = validacao.chave_documento(documento)
    if not chave:
        return None
    sql = (
        f"SELECT nome FROM {tabela} "
        "WHERE regexp_replace(upper(documento), '[^0-9A-Z]', '', 'g') = %s"
    )
    params: list[Any] = [chave]
    if ignorar_id:
        sql += " AND id <> %s::uuid"
        params.append(ignorar_id)
    df = query_df(sql + " LIMIT 1", params)
    return None if df.empty else str(df.iloc[0]["nome"])


def _checar_duplicado(tabela: str, documento: Any, ignorar_id: Optional[str] = None) -> None:
    if not documento:
        return
    dono = documento_em_uso(tabela, str(documento), ignorar_id)
    if dono:
        raise DadosInvalidos({"documento": f"Documento já cadastrado para {dono}."})


def _normalizar_pessoa(dados: dict[str, Any]) -> dict[str, Any]:
    cols = {k: _limpar(v) for k, v in dados.items() if k in _PESSOA_CAMPOS or k == "ativo"}
    if cols.get("estado"):
        cols["estado"] = str(cols["estado"]).upper()
    return cols


def _inserir_pessoa(tabela: str, nome: str, **dados: Any) -> dict:
    cols = _normalizar_pessoa(validar_pessoa({**dados, "nome": nome}))
    _checar_duplicado(tabela, cols.get("documento"))
    nomes = ", ".join(cols)
    marcadores = ", ".join(["%s"] * len(cols))
    return execute_returning(
        f"INSERT INTO {tabela} ({nomes}) VALUES ({marcadores}) RETURNING *",
        list(cols.values()),
    )


def _atualizar_pessoa(
    tabela: str, registro_id: str, anterior: Optional[dict[str, Any]] = None, **fields: Any
) -> None:
    cols = _normalizar_pessoa(validar_pessoa(fields, anterior))
    if not cols:
        return
    anterior_doc = validacao.chave_documento((anterior or {}).get("documento"))
    if validacao.chave_documento(cols.get("documento")) != anterior_doc:
        _checar_duplicado(tabela, cols.get("documento"), registro_id)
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


def atualizar_cliente(
    cliente_id: str, anterior: Optional[dict[str, Any]] = None, **fields: Any
) -> None:
    _atualizar_pessoa("clientes", cliente_id, anterior, **fields)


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


def atualizar_fornecedor(
    fornecedor_id: str, anterior: Optional[dict[str, Any]] = None, **fields: Any
) -> None:
    _atualizar_pessoa("fornecedores", fornecedor_id, anterior, **fields)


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


_PRODUTO_CAMPOS = {
    "nome", "categoria", "descricao", "unidade", "localizacao",
    "preco_custo", "preco_atacado", "preco_revenda", "estoque_minimo", "ativo",
    "foto_path",
}
_PRODUTO_VALORES = {
    "preco_custo": "Preço de custo",
    "preco_atacado": "Preço atacado",
    "preco_revenda": "Preço revenda",
    "estoque_minimo": "Estoque mínimo",
}


def _validar_produto(cols: dict[str, Any]) -> dict[str, Any]:
    """Valida e limpa os campos de produto presentes em `cols`."""
    saida = dict(cols)
    if "nome" in saida:
        saida["nome"] = str(saida["nome"] or "").strip()
        if not saida["nome"]:
            raise ValueError("Informe o nome do produto.")
    if "categoria" in saida and saida["categoria"] not in CATEGORIAS:
        raise ValueError(f"Categoria inválida: {saida['categoria']}")
    if "unidade" in saida:
        saida["unidade"] = str(saida["unidade"] or "").strip().upper() or "UN"
    if "descricao" in saida:
        saida["descricao"] = str(saida["descricao"] or "").strip() or None
    if "localizacao" in saida:
        saida["localizacao"] = str(saida["localizacao"] or "").strip().upper() or None
    for campo, rotulo in _PRODUTO_VALORES.items():
        if campo in saida:
            try:
                saida[campo] = float(saida[campo] or 0)
            except (TypeError, ValueError):
                raise ValueError(f"{rotulo} inválido.") from None
            if saida[campo] < 0:
                raise ValueError(f"{rotulo} não pode ser negativo.")
    return saida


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
    usuario_email: str = "",
    localizacao: str = "",
) -> dict:
    """Cadastra o produto; o estoque inicial entra como movimentação no histórico."""
    cols = _validar_produto({
        "nome": nome, "categoria": categoria, "descricao": descricao, "unidade": unidade,
        "preco_custo": preco_custo, "preco_atacado": preco_atacado,
        "preco_revenda": preco_revenda, "estoque_minimo": estoque_minimo,
        "localizacao": localizacao,
    })
    try:
        inicial = float(estoque_atual or 0)
    except (TypeError, ValueError):
        raise ValueError("Estoque inicial inválido.") from None
    if inicial < 0:
        raise ValueError("Estoque inicial não pode ser negativo.")

    nomes = ", ".join(cols)
    marcadores = ", ".join(["%s"] * len(cols))
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"INSERT INTO produtos ({nomes}) VALUES ({marcadores}) RETURNING id",
                list(cols.values()),
            )
            produto_id = str(cur.fetchone()[0])
            if inicial > 0:
                estoque.registrar_movimentacao(
                    produto_id=produto_id,
                    tipo="Entrada",
                    origem="Ajuste_manual",
                    quantidade=inicial,
                    observacao="Estoque inicial",
                    usuario_email=usuario_email,
                    cur=cur,
                )
    return obter_produto(produto_id) or {"id": produto_id}


def atualizar_produto(
    produto_id: str,
    novo_saldo: Optional[float] = None,
    motivo: str = "",
    usuario_email: str = "",
    **fields: Any,
) -> None:
    """Atualiza os campos do produto e, se `novo_saldo` vier, ajusta o estoque.

    Tudo numa transação só: se o ajuste falhar, nenhum campo é gravado.
    """
    cols = _validar_produto({k: v for k, v in fields.items() if k in _PRODUTO_CAMPOS})
    if novo_saldo is not None and not (motivo or "").strip():
        raise ValueError("Informe o motivo do ajuste de estoque.")
    if not cols and novo_saldo is None:
        return
    with get_connection() as conn:
        with conn.cursor() as cur:
            if cols:
                sets = ", ".join(f"{k} = %s" for k in cols)
                cur.execute(
                    f"UPDATE produtos SET {sets}, updated_at = NOW() WHERE id = %s",
                    list(cols.values()) + [produto_id],
                )
                if cur.rowcount == 0:
                    raise ValueError("Produto não encontrado.")
            if novo_saldo is not None:
                estoque.ajuste_manual(
                    produto_id, float(novo_saldo), motivo.strip(),
                    usuario_email=usuario_email, cur=cur,
                )


def inativar_produto(produto_id: str) -> None:
    atualizar_produto(produto_id, ativo=False)


def obter_produto(produto_id: str) -> Optional[dict]:
    df = query_df("SELECT * FROM produtos WHERE id = %s", (produto_id,))
    if df.empty:
        return None
    return df.iloc[0].to_dict()
