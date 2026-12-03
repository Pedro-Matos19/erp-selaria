from __future__ import annotations

from datetime import date

import streamlit as st

from services import cadastro, compras
from ui import componentes as comp, constantes as const, formatacao as fmt
from ui.auth import current_email


def render() -> None:
    comp.page_header("Compras")

    top_l, top_r = st.columns([3, 1], vertical_alignment="bottom")
    with top_l:
        filtro = st.selectbox("Status", const.STATUS_MOV, key="cp_status_f")
    with top_r:
        if st.button("Nova compra", type="primary", use_container_width=True, key="btn_nova_compra"):
            _dialog_nova_compra()

    codigo = const.status_mov_codigo(filtro)
    df = compras.listar_compras(None if codigo == "todos" else codigo)
    if df.empty:
        comp.empty_state("Nenhuma compra", "Clique em Nova compra para registrar uma aquisição.")
        return

    row = comp.select_row(df, const.COLS_COMPRA, key=f"cp_table_{filtro}")
    if row is None:
        st.caption("Selecione uma compra para ver os itens e confirmar o rascunho.")
        return

    st.caption(f"{row['numero']} · {row['fornecedor']}")
    comp.show_frame(compras.itens_compra(str(row["id"])), const.COLS_ITEM)

    if fmt.codigo(row["status"]) != "Rascunho":
        st.caption(f"Compra {fmt.legenda(row['status'], 'status').lower()}.")
        return

    c1, c2, _ = st.columns([1, 1, 2])
    if c1.button("Confirmar compra", type="primary", key="cp_confirm"):
        try:
            result = compras.confirmar_compra(str(row["id"]), usuario_email=current_email())
            st.success(f"Compra {result['numero']} confirmada. Estoque atualizado e conta a pagar gerada.")
            st.rerun()
        except Exception as e:
            st.error(str(e))
    if c2.button("Cancelar rascunho", key="cp_cancel"):
        try:
            compras.cancelar_compra(str(row["id"]))
            st.warning("Compra cancelada.")
            st.rerun()
        except Exception as e:
            st.error(str(e))


@st.dialog("Nova compra", width="large")
def _dialog_nova_compra() -> None:
    fornecedores = cadastro.listar_fornecedores()
    produtos = cadastro.listar_produtos()
    if fornecedores.empty or produtos.empty:
        st.warning("Cadastre fornecedores e produtos antes de registrar compras.")
        return

    forn_map = const.mapa_rotulos(
        [(str(r["nome"]), str(r["id"])) for _, r in fornecedores.iterrows()]
    )
    prod_map = const.mapa_rotulos(
        [
            (fmt.rotulo_produto(r["nome"], r["estoque_atual"], r.get("unidade")), str(r["id"]))
            for _, r in produtos.iterrows()
        ]
    )
    prod_nome = {str(r["id"]): str(r["nome"]) for _, r in produtos.iterrows()}
    prod_preco = {str(r["id"]): float(r["preco_custo"]) for _, r in produtos.iterrows()}

    if "compra_itens" not in st.session_state:
        st.session_state.compra_itens = []

    fornecedor = st.selectbox("Fornecedor", list(forn_map.keys()))
    data_c = st.date_input("Data da compra", value=date.today(), format="DD/MM/YYYY")
    obs = st.text_input("Observações")

    comp.section_title("Itens")
    c1, c2, c3, c4 = st.columns([3, 1, 1.2, 1.2], vertical_alignment="bottom")
    prod = c1.selectbox("Produto", list(prod_map.keys()), key="cp_prod")
    pid = prod_map[prod]
    qty = c2.number_input("Qtd", min_value=0.001, value=1.0, step=1.0, key="cp_qty")
    preco = c3.number_input(
        "Preço unitário",
        min_value=0.0,
        value=prod_preco.get(pid, 0.0),
        step=0.01,
        key=f"cp_preco_{pid}",
    )
    if c4.button("Adicionar", type="primary", key="cp_add", use_container_width=True):
        st.session_state.compra_itens.append(
            {
                "produto_id": pid,
                "produto": prod_nome[pid],
                "quantidade": qty,
                "preco_unitario": preco,
            }
        )
        st.rerun(scope="fragment")

    itens = st.session_state.compra_itens
    comp.render_linhas("compra_itens", "cp")

    col_a, col_b, col_c = st.columns(3)
    if col_a.button("Limpar itens", disabled=not itens, key="cp_clear"):
        st.session_state.compra_itens = []
        st.rerun(scope="fragment")
    if col_b.button("Salvar rascunho", type="primary", disabled=not itens, key="cp_save"):
        try:
            result = compras.criar_compra(
                fornecedor_id=forn_map[fornecedor],
                itens=st.session_state.compra_itens,
                data_compra=data_c,
                observacoes=obs,
                usuario_email=current_email(),
            )
            st.session_state.compra_itens = []
            st.success(f"Compra {result['numero']} salva como rascunho.")
            st.rerun()
        except Exception as e:
            st.error(str(e))
    if col_c.button("Fechar", key="cp_close"):
        st.rerun()
