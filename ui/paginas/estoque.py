from __future__ import annotations

import streamlit as st

from services import cadastro, estoque
from ui import componentes as comp, constantes as const, formatacao as fmt
from ui.auth import current_email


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
                st.caption("Selecione um produto para ajustar o saldo.")
            elif st.button("Ajustar selecionado", type="primary", key="btn_ajuste"):
                _dialog_ajuste(str(row["id"]), str(row["nome"]), float(row["estoque_atual"]))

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


@st.dialog("Ajuste manual de estoque", width="large")
def _dialog_ajuste(pid: str, nome: str, atual: float) -> None:
    st.write(f"**{nome}**")
    st.caption(f"Saldo atual: {fmt.format_qty(atual)}")
    novo = st.number_input("Novo saldo", min_value=0.0, value=atual, step=1.0)
    obs = st.text_input("Motivo do ajuste *")
    col_a, col_b = st.columns(2)
    if col_a.button("Aplicar ajuste", type="primary"):
        if not obs.strip():
            st.error("Informe o motivo.")
        else:
            try:
                result = estoque.ajuste_manual(pid, novo, obs, usuario_email=current_email())
                if result.get("alterado"):
                    st.success(f"Saldo atualizado para {fmt.format_qty(result['saldo_apos'])}.")
                else:
                    st.info("Saldo inalterado.")
                st.rerun()
            except Exception as e:
                st.error(str(e))
    if col_b.button("Fechar", key="aj_close"):
        st.rerun()
