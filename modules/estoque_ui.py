"""UI — módulo de Estoque."""

from __future__ import annotations

import streamlit as st

from modules import ui_shell
from modules.auth_utils import current_email
from services import cadastro, estoque


def render() -> None:
    ui_shell.page_header(
        "Estoque",
        "Saldos, histórico imutável e ajustes manuais de inventário.",
    )

    tab_saldo, tab_hist, tab_ajuste = st.tabs(["Saldos", "Histórico", "Ajuste manual"])

    with tab_saldo:
        apenas_min = st.checkbox("Somente abaixo do mínimo")
        df = estoque.listar_saldos(abaixo_minimo=apenas_min)
        st.dataframe(df, use_container_width=True, hide_index=True)
        if not df.empty and (df["abaixo_minimo"] == True).any():  # noqa: E712
            st.warning("Há produtos abaixo do estoque mínimo.")

    with tab_hist:
        produtos = cadastro.listar_produtos(apenas_ativos=False)
        opcoes = {"Todos": None}
        if not produtos.empty:
            opcoes.update({r["nome"]: str(r["id"]) for _, r in produtos.iterrows()})
        escolha = st.selectbox("Filtrar produto", list(opcoes.keys()))
        hist = estoque.historico(produto_id=opcoes[escolha])
        st.dataframe(hist, use_container_width=True, hide_index=True)

    with tab_ajuste:
        produtos = cadastro.listar_produtos()
        if produtos.empty:
            st.info("Nenhum produto ativo.")
            return
        opcoes = {
            f"{r['nome']} (atual: {r['estoque_atual']})": (str(r["id"]), float(r["estoque_atual"]))
            for _, r in produtos.iterrows()
        }
        escolha = st.selectbox("Produto", list(opcoes.keys()), key="aj_prod")
        pid, atual = opcoes[escolha]
        novo = st.number_input("Novo saldo", min_value=0.0, value=atual, step=1.0)
        obs = st.text_input("Motivo do ajuste *")
        if st.button("Aplicar ajuste", type="primary"):
            if not obs.strip():
                st.error("Informe o motivo")
            else:
                try:
                    result = estoque.ajuste_manual(
                        pid, novo, obs, usuario_email=current_email()
                    )
                    if result.get("alterado"):
                        st.success(f"Saldo atualizado para {result['saldo_apos']}")
                    else:
                        st.info("Saldo inalterado")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
