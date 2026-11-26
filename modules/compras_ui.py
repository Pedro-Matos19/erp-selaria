"""UI — módulo de Compras."""

from __future__ import annotations

from datetime import date

import streamlit as st

from modules import ui_shell
from modules.auth_utils import current_email
from services import cadastro, compras


def render() -> None:
    ui_shell.page_header(
        "Compras",
        "Aquisições → entrada de estoque e contas a pagar na confirmação.",
    )

    tab_nova, tab_lista = st.tabs(["Nova compra", "Listagem"])

    with tab_nova:
        _nova()
    with tab_lista:
        _lista()


def _nova() -> None:
    fornecedores = cadastro.listar_fornecedores()
    produtos = cadastro.listar_produtos()
    if fornecedores.empty or produtos.empty:
        st.warning("Cadastre fornecedores e produtos antes de registrar compras.")
        return

    forn_map = {r["nome"]: str(r["id"]) for _, r in fornecedores.iterrows()}
    prod_map = {
        f"{r['nome']} (estoque: {r['estoque_atual']})": str(r["id"])
        for _, r in produtos.iterrows()
    }
    prod_preco = {str(r["id"]): float(r["preco_custo"]) for _, r in produtos.iterrows()}

    if "compra_itens" not in st.session_state:
        st.session_state.compra_itens = []

    fornecedor = st.selectbox("Fornecedor", list(forn_map.keys()))
    data_c = st.date_input("Data da compra", value=date.today())
    obs = st.text_input("Observações")

    st.subheader("Itens")
    c1, c2, c3, c4 = st.columns([3, 1, 1, 1])
    prod = c1.selectbox("Produto", list(prod_map.keys()), key="cp_prod")
    pid = prod_map[prod]
    qty = c2.number_input("Qtd", min_value=0.001, value=1.0, step=1.0, key="cp_qty")
    preco = c3.number_input(
        "Preço unit.",
        min_value=0.0,
        value=prod_preco.get(pid, 0.0),
        step=0.01,
        key=f"cp_preco_{pid}",
    )
    if c4.button("Adicionar item"):
        st.session_state.compra_itens.append(
            {"produto_id": pid, "produto": prod, "quantidade": qty, "preco_unitario": preco}
        )

    if st.session_state.compra_itens:
        st.dataframe(st.session_state.compra_itens, use_container_width=True, hide_index=True)
        total = sum(i["quantidade"] * i["preco_unitario"] for i in st.session_state.compra_itens)
        st.metric("Total", f"R$ {total:,.2f}")

        col_a, col_b = st.columns(2)
        if col_a.button("Limpar itens"):
            st.session_state.compra_itens = []
            st.rerun()
        if col_b.button("Salvar como rascunho", type="primary"):
            try:
                result = compras.criar_compra(
                    fornecedor_id=forn_map[fornecedor],
                    itens=st.session_state.compra_itens,
                    data_compra=data_c,
                    observacoes=obs,
                    usuario_email=current_email(),
                )
                st.session_state.compra_itens = []
                st.success(f"Compra {result['numero']} criada (rascunho)")
                st.rerun()
            except Exception as e:
                st.error(str(e))
    else:
        st.info("Adicione itens à compra.")


def _lista() -> None:
    filtro = st.selectbox(
        "Status",
        ["todos", "rascunho", "confirmada", "cancelada"],
        key="cp_status_f",
    )
    df = compras.listar_compras(None if filtro == "todos" else filtro)
    st.dataframe(df, use_container_width=True, hide_index=True)

    rascunhos = compras.listar_compras("rascunho")
    if rascunhos.empty:
        ui_shell.empty_state(
            "Nenhuma compra em rascunho",
            "Crie uma compra na aba Nova compra e confirme aqui.",
        )
        return

    opcoes = {
        f"{r['numero']} — {r['fornecedor']} — R$ {r['valor_total']:.2f}": str(r["id"])
        for _, r in rascunhos.iterrows()
    }
    escolha = st.selectbox("Compra em rascunho", list(opcoes.keys()))
    cid = opcoes[escolha]
    st.dataframe(compras.itens_compra(cid), use_container_width=True, hide_index=True)

    c1, c2 = st.columns(2)
    if c1.button("Confirmar compra", type="primary"):
        try:
            result = compras.confirmar_compra(cid, usuario_email=current_email())
            st.success(
                f"Confirmada {result['numero']}: estoque atualizado e conta a pagar gerada."
            )
            st.rerun()
        except Exception as e:
            st.error(str(e))
    if c2.button("Cancelar rascunho"):
        try:
            compras.cancelar_compra(cid)
            st.warning("Compra cancelada")
            st.rerun()
        except Exception as e:
            st.error(str(e))
