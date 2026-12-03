from __future__ import annotations

import streamlit as st

from services import cadastro, estoque
from ui import componentes as comp, constantes as const
from ui import produto_form as pf


def render() -> None:
    comp.page_header("Estoque")

    tab_saldo, tab_hist = st.tabs(["Saldos", "Histórico"])

    with tab_saldo:
        apenas_min = st.checkbox("Somente abaixo do mínimo")
        df = estoque.listar_saldos(abaixo_minimo=apenas_min)
        if df.empty:
            comp.empty_state("Sem saldos", "Cadastre produtos ou confirme compras.")
        else:
            # 35px por linha + cabeçalho; mostra tudo sem rolagem interna até ~20 linhas
            altura = min(35 * (len(df) + 1) + 3, 738)
            row = comp.select_row(df, const.COLS_SALDO, key=f"est_table_{apenas_min}", height=altura)
            if not apenas_min and df["abaixo_minimo"].eq(True).any():
                st.warning("Há produtos abaixo do estoque mínimo.")
            if row is None:
                st.caption("Selecione um produto para editar.")
            elif st.button("Editar produto", type="primary", key="btn_ajuste"):
                pf.dialog_editar_produto(str(row["id"]))

    with tab_hist:
        produtos = cadastro.listar_produtos(apenas_ativos=False)
        opcoes = {"Todos": None}
        if not produtos.empty:
            opcoes.update(const.mapa_rotulos(
                [(str(r["nome"]), str(r["id"])) for _, r in produtos.iterrows()]
            ))
        escolha = st.selectbox("Produto", list(opcoes.keys()))
        hist = estoque.historico(produto_id=opcoes[escolha])
        if hist.empty:
            comp.empty_state("Sem movimentações", "Confirme uma compra, uma venda ou um ajuste.")
        else:
            comp.show_frame(hist, const.COLS_HIST)

