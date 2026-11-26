"""UI — módulo de Vendas."""

from __future__ import annotations

from datetime import date

import streamlit as st

from modules import ui_shell
from modules.auth_utils import current_email
from services import cadastro, vendas


def render() -> None:
    ui_shell.page_header(
        "Vendas",
        "Vendas de arreios → baixa de estoque e contas a receber na confirmação.",
    )

    tab_nova, tab_lista = st.tabs(["Nova venda", "Listagem"])
    with tab_nova:
        _nova()
    with tab_lista:
        _lista()


def _nova() -> None:
    clientes = cadastro.listar_clientes()
    produtos = cadastro.listar_produtos()
    if clientes.empty or produtos.empty:
        st.warning("Cadastre clientes e produtos antes de registrar vendas.")
        return

    cli_map = {r["nome"]: str(r["id"]) for _, r in clientes.iterrows()}
    prod_map = {
        f"{r['nome']} (estoque: {r['estoque_atual']})": str(r["id"])
        for _, r in produtos.iterrows()
    }
    prod_preco = {str(r["id"]): float(r["preco_venda"]) for _, r in produtos.iterrows()}
    prod_estoque = {str(r["id"]): float(r["estoque_atual"]) for _, r in produtos.iterrows()}

    if "venda_itens" not in st.session_state:
        st.session_state.venda_itens = []

    cliente = st.selectbox("Cliente", list(cli_map.keys()))
    data_v = st.date_input("Data da venda", value=date.today())
    obs = st.text_input("Observações", key="vd_obs")

    st.subheader("Itens")
    c1, c2, c3, c4 = st.columns([3, 1, 1, 1])
    prod = c1.selectbox("Produto", list(prod_map.keys()), key="vd_prod")
    pid = prod_map[prod]
    qty = c2.number_input("Qtd", min_value=0.001, value=1.0, step=1.0, key="vd_qty")
    preco = c3.number_input(
        "Preço unit.",
        min_value=0.0,
        value=prod_preco.get(pid, 0.0),
        step=0.01,
        key=f"vd_preco_{pid}",
    )
    if c4.button("Adicionar item", key="vd_add"):
        if qty > prod_estoque.get(pid, 0):
            st.warning(
                "Quantidade maior que o estoque disponível — "
                "a confirmação da venda validará o saldo."
            )
        st.session_state.venda_itens.append(
            {"produto_id": pid, "produto": prod, "quantidade": qty, "preco_unitario": preco}
        )

    if st.session_state.venda_itens:
        st.dataframe(st.session_state.venda_itens, use_container_width=True, hide_index=True)
        total = sum(i["quantidade"] * i["preco_unitario"] for i in st.session_state.venda_itens)
        st.metric("Total", f"R$ {total:,.2f}")

        col_a, col_b = st.columns(2)
        if col_a.button("Limpar itens", key="vd_clear"):
            st.session_state.venda_itens = []
            st.rerun()
        if col_b.button("Salvar como rascunho", type="primary", key="vd_save"):
            try:
                result = vendas.criar_venda(
                    cliente_id=cli_map[cliente],
                    itens=st.session_state.venda_itens,
                    data_venda=data_v,
                    observacoes=obs,
                    usuario_email=current_email(),
                )
                st.session_state.venda_itens = []
                st.success(f"Venda {result['numero']} criada (rascunho)")
                st.rerun()
            except Exception as e:
                st.error(str(e))
    else:
        st.info("Adicione itens à venda.")


def _lista() -> None:
    filtro = st.selectbox(
        "Status",
        ["todos", "rascunho", "confirmada", "cancelada"],
        key="vd_status_f",
    )
    df = vendas.listar_vendas(None if filtro == "todos" else filtro)
    st.dataframe(df, use_container_width=True, hide_index=True)

    rascunhos = vendas.listar_vendas("rascunho")
    if rascunhos.empty:
        ui_shell.empty_state(
            "Nenhuma venda em rascunho",
            "Crie uma venda na aba Nova venda e confirme aqui.",
        )
        return

    opcoes = {
        f"{r['numero']} — {r['cliente']} — R$ {r['valor_total']:.2f}": str(r["id"])
        for _, r in rascunhos.iterrows()
    }
    escolha = st.selectbox("Venda em rascunho", list(opcoes.keys()), key="vd_sel")
    vid = opcoes[escolha]
    st.dataframe(vendas.itens_venda(vid), use_container_width=True, hide_index=True)

    c1, c2 = st.columns(2)
    if c1.button("Confirmar venda", type="primary"):
        try:
            result = vendas.confirmar_venda(vid, usuario_email=current_email())
            st.success(
                f"Confirmada {result['numero']}: estoque baixado e conta a receber gerada."
            )
            st.rerun()
        except Exception as e:
            st.error(str(e))
    if c2.button("Cancelar rascunho", key="vd_cancel"):
        try:
            vendas.cancelar_venda(vid)
            st.warning("Venda cancelada")
            st.rerun()
        except Exception as e:
            st.error(str(e))
