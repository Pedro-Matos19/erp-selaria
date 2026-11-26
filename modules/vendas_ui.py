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

    top_l, top_r = st.columns([3, 1], vertical_alignment="bottom")
    with top_l:
        filtro = st.selectbox("Status", ui_shell.STATUS_MOV, key="vd_status_f")
    with top_r:
        if st.button("Nova venda", type="primary", use_container_width=True, key="btn_nova_venda"):
            _dialog_nova_venda()

    codigo = ui_shell.status_mov_codigo(filtro)
    df = vendas.listar_vendas(None if codigo == "todos" else codigo)
    if df.empty:
        ui_shell.empty_state("Nenhuma venda", "Clique em Nova venda para registrar.")
        return

    row = ui_shell.select_row(df, ui_shell.COLS_VENDA, key=f"vd_table_{filtro}")
    if row is None:
        st.caption("Selecione uma venda para ver os itens e confirmar o rascunho.")
        return

    st.caption(f"{row['numero']} · {row['cliente']}")
    ui_shell.show_frame(vendas.itens_venda(str(row["id"])), ui_shell.COLS_ITEM)

    if ui_shell.codigo(row["status"]) != "rascunho":
        st.caption(f"Venda {ui_shell.legenda(row['status'], 'status').lower()}.")
        return

    c1, c2, _ = st.columns([1, 1, 2])
    if c1.button("Confirmar venda", type="primary", key="vd_confirm"):
        try:
            result = vendas.confirmar_venda(str(row["id"]), usuario_email=current_email())
            st.success(f"Venda {result['numero']} confirmada. Estoque baixado e conta a receber gerada.")
            st.rerun()
        except Exception as e:
            st.error(str(e))
    if c2.button("Cancelar rascunho", key="vd_cancel"):
        try:
            vendas.cancelar_venda(str(row["id"]))
            st.warning("Venda cancelada.")
            st.rerun()
        except Exception as e:
            st.error(str(e))


@st.dialog("Nova venda", width="large")
def _dialog_nova_venda() -> None:
    clientes = cadastro.listar_clientes()
    produtos = cadastro.listar_produtos()
    if clientes.empty or produtos.empty:
        st.warning("Cadastre clientes e produtos antes de registrar vendas.")
        return

    cli_map = ui_shell.mapa_rotulos(
        [(str(r["nome"]), str(r["id"])) for _, r in clientes.iterrows()]
    )
    prod_map = ui_shell.mapa_rotulos(
        [
            (ui_shell.rotulo_produto(r["nome"], r["estoque_atual"], r.get("unidade")), str(r["id"]))
            for _, r in produtos.iterrows()
        ]
    )
    prod_nome = {str(r["id"]): str(r["nome"]) for _, r in produtos.iterrows()}
    prod_preco = {str(r["id"]): float(r["preco_venda"]) for _, r in produtos.iterrows()}
    prod_estoque = {str(r["id"]): float(r["estoque_atual"]) for _, r in produtos.iterrows()}

    if "venda_itens" not in st.session_state:
        st.session_state.venda_itens = []

    cliente = st.selectbox("Cliente", list(cli_map.keys()))
    data_v = st.date_input("Data da venda", value=date.today(), format="DD/MM/YYYY")
    obs = st.text_input("Observações", key="vd_obs")

    st.markdown("**Itens**")
    c1, c2, c3, c4 = st.columns([3, 1, 1.2, 1.2], vertical_alignment="bottom")
    prod = c1.selectbox("Produto", list(prod_map.keys()), key="vd_prod")
    pid = prod_map[prod]
    qty = c2.number_input("Qtd", min_value=0.001, value=1.0, step=1.0, key="vd_qty")
    preco = c3.number_input(
        "Preço unitário",
        min_value=0.0,
        value=prod_preco.get(pid, 0.0),
        step=0.01,
        key=f"vd_preco_{pid}",
    )
    if c4.button("Adicionar", type="primary", key="vd_add", use_container_width=True):
        if qty > prod_estoque.get(pid, 0):
            st.session_state.vd_aviso_estoque = True
        st.session_state.venda_itens.append(
            {
                "produto_id": pid,
                "produto": prod_nome[pid],
                "quantidade": qty,
                "preco_unitario": preco,
            }
        )
        st.rerun(scope="fragment")

    itens = st.session_state.venda_itens
    if st.session_state.pop("vd_aviso_estoque", False):
        st.warning("Quantidade maior que o estoque. A confirmação da venda valida o saldo.")
    ui_shell.render_linhas("venda_itens", "vd")

    col_a, col_b, col_c = st.columns(3)
    if col_a.button("Limpar itens", disabled=not itens, key="vd_clear"):
        st.session_state.venda_itens = []
        st.rerun(scope="fragment")
    if col_b.button("Salvar rascunho", type="primary", disabled=not itens, key="vd_save"):
        try:
            result = vendas.criar_venda(
                cliente_id=cli_map[cliente],
                itens=st.session_state.venda_itens,
                data_venda=data_v,
                observacoes=obs,
                usuario_email=current_email(),
            )
            st.session_state.venda_itens = []
            st.success(f"Venda {result['numero']} salva como rascunho.")
            st.rerun()
        except Exception as e:
            st.error(str(e))
    if col_c.button("Fechar", key="vd_close"):
        st.rerun()
