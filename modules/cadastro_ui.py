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


def _clientes() -> None:
    st.subheader("Clientes")
    with st.form("novo_cliente", clear_on_submit=True):
        c1, c2 = st.columns(2)
        nome = c1.text_input("Nome *")
        documento = c2.text_input("CPF/CNPJ")
        telefone = c1.text_input("Telefone")
        email = c2.text_input("E-mail")
        endereco = st.text_input("Endereço")
        if st.form_submit_button("Cadastrar cliente", type="primary"):
            if not nome.strip():
                st.error("Nome é obrigatório")
            else:
                try:
                    cadastro.criar_cliente(nome, documento, telefone, email, endereco)
                    st.success("Cliente cadastrado")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    filtro_cli = st.selectbox("Filtrar", ["ativos", "todos", "inativos"], key="cli_f")
    df = cadastro.listar_clientes(apenas_ativos=(filtro_cli == "ativos"))
    if filtro_cli == "inativos" and not df.empty:
        df = df[df["ativo"] == False]  # noqa: E712
    st.dataframe(df, use_container_width=True, hide_index=True)

    if not df.empty:
        with st.expander("Editar / inativar cliente"):
            opcoes = {f"{r['nome']} ({r['id']})": str(r["id"]) for _, r in df.iterrows()}
            escolha = st.selectbox("Cliente", list(opcoes.keys()), key="edit_cli")
            cid = opcoes[escolha]
            row = df[df["id"].astype(str) == cid].iloc[0]
            n = st.text_input("Nome", value=row["nome"], key="cli_n")
            d = st.text_input("Documento", value=row.get("documento") or "", key="cli_d")
            t = st.text_input("Telefone", value=row.get("telefone") or "", key="cli_t")
            e = st.text_input("E-mail", value=row.get("email") or "", key="cli_e")
            en = st.text_input("Endereço", value=row.get("endereco") or "", key="cli_en")
            ativo = st.checkbox("Ativo", value=bool(row["ativo"]), key="cli_a")
            if st.button("Salvar cliente"):
                cadastro.atualizar_cliente(
                    cid, nome=n, documento=d, telefone=t, email=e, endereco=en, ativo=ativo
                )
                st.success("Atualizado")
                st.rerun()


def _fornecedores() -> None:
    st.subheader("Fornecedores")
    with st.form("novo_forn", clear_on_submit=True):
        c1, c2 = st.columns(2)
        nome = c1.text_input("Nome *", key="fn")
        documento = c2.text_input("CNPJ", key="fd")
        telefone = c1.text_input("Telefone", key="ft")
        email = c2.text_input("E-mail", key="fe")
        endereco = st.text_input("Endereço", key="fen")
        if st.form_submit_button("Cadastrar fornecedor", type="primary"):
            if not nome.strip():
                st.error("Nome é obrigatório")
            else:
                try:
                    cadastro.criar_fornecedor(nome, documento, telefone, email, endereco)
                    st.success("Fornecedor cadastrado")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    filtro_forn = st.selectbox("Filtrar", ["ativos", "todos", "inativos"], key="forn_f")
    df = cadastro.listar_fornecedores(apenas_ativos=(filtro_forn == "ativos"))
    if filtro_forn == "inativos" and not df.empty:
        df = df[df["ativo"] == False]  # noqa: E712
    st.dataframe(df, use_container_width=True, hide_index=True)

    if not df.empty:
        with st.expander("Editar / inativar fornecedor"):
            opcoes = {f"{r['nome']} ({r['id']})": str(r["id"]) for _, r in df.iterrows()}
            escolha = st.selectbox("Fornecedor", list(opcoes.keys()), key="edit_forn")
            fid = opcoes[escolha]
            row = df[df["id"].astype(str) == fid].iloc[0]
            n = st.text_input("Nome", value=row["nome"], key="for_n")
            d = st.text_input("Documento", value=row.get("documento") or "", key="for_d")
            t = st.text_input("Telefone", value=row.get("telefone") or "", key="for_t")
            e = st.text_input("E-mail", value=row.get("email") or "", key="for_e")
            en = st.text_input("Endereço", value=row.get("endereco") or "", key="for_en")
            ativo = st.checkbox("Ativo", value=bool(row["ativo"]), key="for_a")
            if st.button("Salvar fornecedor"):
                cadastro.atualizar_fornecedor(
                    fid, nome=n, documento=d, telefone=t, email=e, endereco=en, ativo=ativo
                )
                st.success("Atualizado")
                st.rerun()


def _produtos() -> None:
    st.subheader("Produtos")
    with st.form("novo_prod", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        nome = c1.text_input("Nome *")
        categoria = c2.selectbox("Categoria", cadastro.CATEGORIAS)
        unidade = c3.text_input("Unidade", value="UN")
        descricao = st.text_input("Descrição")
        c1, c2, c3, c4 = st.columns(4)
        custo = c1.number_input("Preço custo", min_value=0.0, step=0.01)
        venda = c2.number_input("Preço venda", min_value=0.0, step=0.01)
        estoque = c3.number_input("Estoque inicial", min_value=0.0, step=1.0)
        minimo = c4.number_input("Estoque mínimo", min_value=0.0, step=1.0)
        if st.form_submit_button("Cadastrar produto", type="primary"):
            if not nome.strip():
                st.error("Nome é obrigatório")
            else:
                try:
                    cadastro.criar_produto(
                        nome, categoria, descricao, unidade, custo, venda, estoque, minimo
                    )
                    st.success("Produto cadastrado")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    c_f1, c_f2 = st.columns(2)
    filtro_prod = c_f1.selectbox("Filtrar", ["ativos", "todos", "inativos"], key="prod_f")
    cat_f = c_f2.selectbox(
        "Categoria",
        ["todas"] + cadastro.CATEGORIAS,
        key="prod_cat_f",
    )
    df = cadastro.listar_produtos(
        apenas_ativos=(filtro_prod == "ativos"),
        categoria=None if cat_f == "todas" else cat_f,
    )
    if filtro_prod == "inativos" and not df.empty:
        df = df[df["ativo"] == False]  # noqa: E712
    st.dataframe(df, use_container_width=True, hide_index=True)

    if not df.empty:
        with st.expander("Editar / inativar produto"):
            opcoes = {f"{r['nome']} ({r['id']})": str(r["id"]) for _, r in df.iterrows()}
            escolha = st.selectbox("Produto", list(opcoes.keys()), key="edit_prod")
            pid = opcoes[escolha]
            row = df[df["id"].astype(str) == pid].iloc[0]
            n = st.text_input("Nome", value=row["nome"], key="pr_n")
            cat = st.selectbox(
                "Categoria",
                cadastro.CATEGORIAS,
                index=cadastro.CATEGORIAS.index(row["categoria"])
                if row["categoria"] in cadastro.CATEGORIAS
                else 0,
                key="pr_c",
            )
            desc = st.text_input("Descrição", value=row.get("descricao") or "", key="pr_d")
            uni = st.text_input("Unidade", value=row.get("unidade") or "UN", key="pr_u")
            pc = st.number_input("Preço custo", value=float(row["preco_custo"]), key="pr_pc")
            pv = st.number_input("Preço venda", value=float(row["preco_venda"]), key="pr_pv")
            em = st.number_input("Estoque mínimo", value=float(row["estoque_minimo"]), key="pr_em")
            ativo = st.checkbox("Ativo", value=bool(row["ativo"]), key="pr_a")
            if st.button("Salvar produto"):
                cadastro.atualizar_produto(
                    pid,
                    nome=n,
                    categoria=cat,
                    descricao=desc,
                    unidade=uni,
                    preco_custo=pc,
                    preco_venda=pv,
                    estoque_minimo=em,
                    ativo=ativo,
                )
                st.success("Atualizado")
                st.rerun()
