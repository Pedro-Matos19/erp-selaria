from __future__ import annotations

import streamlit as st

from services import estoque, financeiro, operacional
from ui import componentes as comp, constantes as const, formatacao as fmt


def render(user: dict) -> None:
    comp.page_header("Início")
    nome = user.get("name") or user.get("email")
    st.write(f"Olá, **{nome}**.")

    resumo = financeiro.resumo_financeiro()
    baixos = estoque.listar_saldos(abaixo_minimo=True)
    ordens = operacional.listar_ordens()
    abertas = ordens.iloc[0:0]
    if not ordens.empty:
        abertas = ordens[ordens["status"].astype(str).isin(["Aberta", "Em_andamento"])]

    n_os = int(len(abertas))
    n_min = 0 if baixos.empty else int(len(baixos))
    comp.metric_cards(
        [
            ("Ordens em aberto", str(n_os), "alert" if n_os else "default"),
            ("Abaixo do mínimo", str(n_min), "alert" if n_min else "default"),
            ("A pagar", fmt.format_brl(resumo["a_pagar"]), "default"),
            ("A receber", fmt.format_brl(resumo["a_receber"]), "default"),
        ]
    )

    c1, c2, c3, c4 = st.columns(4)
    if c1.button("Ver ordens", use_container_width=True):
        comp.go("Operacional")
    if c2.button("Ver estoque", use_container_width=True):
        comp.go("Estoque")
    if c3.button("Ver a pagar", use_container_width=True):
        comp.go("Financeiro")
    if c4.button("Ver a receber", use_container_width=True):
        comp.go("Financeiro")

    if abertas.empty and baixos.empty:
        st.caption("Nenhuma ordem aberta e nenhum produto abaixo do mínimo.")
        return

    if not abertas.empty:
        st.markdown("**Ordens em aberto**")
        comp.show_frame(abertas, const.COLS_OS_HOME)
    if not baixos.empty:
        st.markdown("**Abaixo do mínimo**")
        comp.show_frame(baixos, const.COLS_SALDO_HOME)
