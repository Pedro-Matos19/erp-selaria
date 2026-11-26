"""UI — módulo de Cadastro."""

from __future__ import annotations

import streamlit as st

from modules import ui_shell
from services import cadastro


def render() -> None:
    ui_shell.page_header(
        "Cadastro",
        "Clientes, fornecedores e produtos — base para compras, vendas e OS.",
    )

    tab_cli, tab_forn, tab_prod = st.tabs(["Clientes", "Fornecedores", "Produtos"])

    with tab_cli:
        _clientes()
    with tab_forn:
        _fornecedores()
    with tab_prod:
        _produtos()


def _botoes_form(ok_label: str = "Salvar") -> tuple[bool, bool]:
    col_ok, col_cancel = st.columns(2)
    submitted = col_ok.form_submit_button(ok_label, type="primary", use_container_width=True)
    cancelled = col_cancel.form_submit_button("Cancelar", use_container_width=True)
    return submitted, cancelled


def _filtrar_situacao(df, situacao: str):
    if situacao == "Inativos" and not df.empty:
        return df[df["ativo"] == False]  # noqa: E712
    return df


# ── Clientes ────────────────────────────────────────────────────────────────


@st.dialog("Cadastrar cliente", width="large")
def _dialog_novo_cliente() -> None:
    with st.form("novo_cliente"):
        c1, c2 = st.columns(2)
        nome = c1.text_input("Nome *")
        documento = c2.text_input("CPF/CNPJ")
        telefone = c1.text_input("Telefone")
        email = c2.text_input("E-mail")
        endereco = st.text_input("Endereço")
        submitted, cancelled = _botoes_form()
        if cancelled:
            st.rerun()
        if submitted:
            if not nome.strip():
                st.error("Informe o nome.")
            else:
                try:
                    cadastro.criar_cliente(nome, documento, telefone, email, endereco)
                    st.success("Cliente cadastrado.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))


@st.dialog("Editar cliente", width="large")
def _dialog_editar_cliente(cid: str, row) -> None:
    with st.form("edit_cliente"):
        c1, c2 = st.columns(2)
        n = c1.text_input("Nome *", value=ui_shell.texto(row["nome"]))
        d = c2.text_input("CPF/CNPJ", value=ui_shell.texto(row.get("documento")))
        t = c1.text_input("Telefone", value=ui_shell.texto(row.get("telefone")))
        e = c2.text_input("E-mail", value=ui_shell.texto(row.get("email")))
        en = st.text_input("Endereço", value=ui_shell.texto(row.get("endereco")))
        ativo = st.checkbox("Ativo", value=bool(row["ativo"]))
        submitted, cancelled = _botoes_form()
        if cancelled:
            st.rerun()
        if submitted:
            if not n.strip():
                st.error("Informe o nome.")
            else:
                cadastro.atualizar_cliente(
                    cid, nome=n, documento=d, telefone=t, email=e, endereco=en, ativo=ativo
                )
                st.success("Cliente atualizado.")
                st.rerun()


def _clientes() -> None:
    top_l, top_r = st.columns([3, 1], vertical_alignment="bottom")
    with top_l:
        situacao = st.selectbox("Situação", ui_shell.SITUACAO, key="cli_f")
    with top_r:
        if st.button("Cadastrar cliente", type="primary", use_container_width=True, key="btn_novo_cli"):
            _dialog_novo_cliente()

    df = cadastro.listar_clientes(apenas_ativos=(situacao == "Ativos"))
    df = _filtrar_situacao(df, situacao)

    if df.empty:
        ui_shell.empty_state("Nenhum cliente", "Clique em Cadastrar cliente para começar.")
        return

    row = ui_shell.select_row(df, ui_shell.COLS_PESSOA, key=f"cli_table_{situacao}")
    if row is None:
        st.caption("Selecione uma linha para editar.")
        return
    if st.button("Editar cliente", type="primary", key="btn_edit_cli"):
        _dialog_editar_cliente(str(row["id"]), row)


# ── Fornecedores ────────────────────────────────────────────────────────────


@st.dialog("Cadastrar fornecedor", width="large")
def _dialog_novo_fornecedor() -> None:
    with st.form("novo_forn"):
        c1, c2 = st.columns(2)
        nome = c1.text_input("Nome *")
        documento = c2.text_input("CNPJ")
        telefone = c1.text_input("Telefone")
        email = c2.text_input("E-mail")
        endereco = st.text_input("Endereço")
        submitted, cancelled = _botoes_form()
        if cancelled:
            st.rerun()
        if submitted:
            if not nome.strip():
                st.error("Informe o nome.")
            else:
                try:
                    cadastro.criar_fornecedor(nome, documento, telefone, email, endereco)
                    st.success("Fornecedor cadastrado.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))


@st.dialog("Editar fornecedor", width="large")
def _dialog_editar_fornecedor(fid: str, row) -> None:
    with st.form("edit_forn"):
        c1, c2 = st.columns(2)
        n = c1.text_input("Nome *", value=ui_shell.texto(row["nome"]))
        d = c2.text_input("CNPJ", value=ui_shell.texto(row.get("documento")))
        t = c1.text_input("Telefone", value=ui_shell.texto(row.get("telefone")))
        e = c2.text_input("E-mail", value=ui_shell.texto(row.get("email")))
        en = st.text_input("Endereço", value=ui_shell.texto(row.get("endereco")))
        ativo = st.checkbox("Ativo", value=bool(row["ativo"]))
        submitted, cancelled = _botoes_form()
        if cancelled:
            st.rerun()
        if submitted:
            if not n.strip():
                st.error("Informe o nome.")
            else:
                cadastro.atualizar_fornecedor(
                    fid, nome=n, documento=d, telefone=t, email=e, endereco=en, ativo=ativo
                )
                st.success("Fornecedor atualizado.")
                st.rerun()


def _fornecedores() -> None:
    top_l, top_r = st.columns([3, 1], vertical_alignment="bottom")
    with top_l:
        situacao = st.selectbox("Situação", ui_shell.SITUACAO, key="forn_f")
    with top_r:
        if st.button(
            "Cadastrar fornecedor", type="primary", use_container_width=True, key="btn_novo_forn"
        ):
            _dialog_novo_fornecedor()

    df = cadastro.listar_fornecedores(apenas_ativos=(situacao == "Ativos"))
    df = _filtrar_situacao(df, situacao)

    if df.empty:
        ui_shell.empty_state("Nenhum fornecedor", "Clique em Cadastrar fornecedor para começar.")
        return

    row = ui_shell.select_row(df, ui_shell.COLS_PESSOA, key=f"forn_table_{situacao}")
    if row is None:
        st.caption("Selecione uma linha para editar.")
        return
    if st.button("Editar fornecedor", type="primary", key="btn_edit_forn"):
        _dialog_editar_fornecedor(str(row["id"]), row)


# ── Produtos ────────────────────────────────────────────────────────────────


def _categorias_labels() -> list[str]:
    return ui_shell.labels_de(cadastro.CATEGORIAS, ui_shell.CATEGORIA_LABEL)


@st.dialog("Cadastrar produto", width="large")
def _dialog_novo_produto() -> None:
    with st.form("novo_prod"):
        c1, c2, c3 = st.columns(3)
        nome = c1.text_input("Nome *")
        categoria = c2.selectbox("Categoria", _categorias_labels())
        unidade = c3.text_input("Unidade", value="UN")
        descricao = st.text_input("Descrição")
        c1, c2, c3, c4 = st.columns(4)
        custo = c1.number_input("Preço de custo", min_value=0.0, step=0.01)
        venda = c2.number_input("Preço de venda", min_value=0.0, step=0.01)
        estoque = c3.number_input("Estoque inicial", min_value=0.0, step=1.0)
        minimo = c4.number_input("Estoque mínimo", min_value=0.0, step=1.0)
        submitted, cancelled = _botoes_form()
        if cancelled:
            st.rerun()
        if submitted:
            if not nome.strip():
                st.error("Informe o nome.")
            else:
                try:
                    cadastro.criar_produto(
                        nome,
                        ui_shell.codigo_de(categoria, ui_shell.CATEGORIA_LABEL),
                        descricao,
                        unidade,
                        custo,
                        venda,
                        estoque,
                        minimo,
                    )
                    st.success("Produto cadastrado.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))


@st.dialog("Editar produto", width="large")
def _dialog_editar_produto(pid: str, row) -> None:
    labels = _categorias_labels()
    atual = ui_shell.CATEGORIA_LABEL.get(str(row["categoria"]), labels[0])
    with st.form("edit_prod"):
        c1, c2, c3 = st.columns(3)
        n = c1.text_input("Nome *", value=ui_shell.texto(row["nome"]))
        cat = c2.selectbox(
            "Categoria",
            labels,
            index=labels.index(atual) if atual in labels else 0,
        )
        uni = c3.text_input("Unidade", value=ui_shell.texto(row.get("unidade")) or "UN")
        desc = st.text_input("Descrição", value=ui_shell.texto(row.get("descricao")))
        c1, c2, c3 = st.columns(3)
        pc = c1.number_input("Preço de custo", min_value=0.0, value=float(row["preco_custo"]), step=0.01)
        pv = c2.number_input("Preço de venda", min_value=0.0, value=float(row["preco_venda"]), step=0.01)
        em = c3.number_input(
            "Estoque mínimo", min_value=0.0, value=float(row["estoque_minimo"]), step=1.0
        )
        ativo = st.checkbox("Ativo", value=bool(row["ativo"]))
        submitted, cancelled = _botoes_form()
        if cancelled:
            st.rerun()
        if submitted:
            if not n.strip():
                st.error("Informe o nome.")
            else:
                cadastro.atualizar_produto(
                    pid,
                    nome=n,
                    categoria=ui_shell.codigo_de(cat, ui_shell.CATEGORIA_LABEL),
                    descricao=desc,
                    unidade=uni,
                    preco_custo=pc,
                    preco_venda=pv,
                    estoque_minimo=em,
                    ativo=ativo,
                )
                st.success("Produto atualizado.")
                st.rerun()


def _produtos() -> None:
    c_f1, c_f2, c_f3 = st.columns([2, 2, 1], vertical_alignment="bottom")
    with c_f1:
        situacao = st.selectbox("Situação", ui_shell.SITUACAO, key="prod_f")
    with c_f2:
        cat_f = st.selectbox("Categoria", ["Todas"] + _categorias_labels(), key="prod_cat_f")
    with c_f3:
        if st.button("Cadastrar produto", type="primary", use_container_width=True, key="btn_novo_prod"):
            _dialog_novo_produto()

    categoria = None if cat_f == "Todas" else ui_shell.codigo_de(cat_f, ui_shell.CATEGORIA_LABEL)
    df = cadastro.listar_produtos(apenas_ativos=(situacao == "Ativos"), categoria=categoria)
    df = _filtrar_situacao(df, situacao)

    if df.empty:
        ui_shell.empty_state("Nenhum produto", "Clique em Cadastrar produto para começar.")
        return

    row = ui_shell.select_row(df, ui_shell.COLS_PRODUTO, key=f"prod_table_{situacao}_{cat_f}")
    if row is None:
        st.caption("Selecione uma linha para editar.")
        return
    if st.button("Editar produto", type="primary", key="btn_edit_prod"):
        _dialog_editar_produto(str(row["id"]), row)
