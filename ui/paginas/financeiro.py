from __future__ import annotations

import streamlit as st

from services import financeiro
from ui import componentes as comp, constantes as const, formatacao as fmt


def render() -> None:
    comp.page_header("Financeiro")

    try:
        resumo = financeiro.resumo_financeiro()
    except Exception as e:
        st.error(f"Erro ao carregar resumo: {e}")
        return

    saldo = float(resumo["saldo_projetado"])
    comp.metric_cards(
        [
            ("A pagar", fmt.format_brl(resumo["a_pagar"]), "default"),
            ("A receber", fmt.format_brl(resumo["a_receber"]), "default"),
            ("Saldo projetado", fmt.format_brl(saldo), "negative" if saldo < 0 else "default"),
            ("Serviços no mês", fmt.format_brl(resumo["servicos_mes"]), "default"),
            ("Vendas no mês", fmt.format_brl(resumo["vendas_mes"]), "default"),
            ("Compras no mês", fmt.format_brl(resumo["compras_mes"]), "default"),
            ("Recebido no mês", fmt.format_brl(resumo["recebido_mes"]), "default"),
        ]
    )

    tab_pagar, tab_receber = st.tabs(["Contas a pagar", "Contas a receber"])

    with tab_pagar:
        _contas(
            "pagar",
            financeiro.listar_contas_pagar,
            const.COLS_PAGAR,
            financeiro.pagar_conta,
            financeiro.cancelar_conta_pagar,
            "Marcar como pago",
            "Conta paga.",
            "Conta a pagar cancelada.",
            "Nenhuma conta a pagar",
        )

    with tab_receber:
        _contas(
            "receber",
            financeiro.listar_contas_receber,
            const.COLS_RECEBER,
            financeiro.receber_conta,
            financeiro.cancelar_conta_receber,
            "Marcar como recebido",
            "Conta recebida.",
            "Conta a receber cancelada.",
            "Nenhuma conta a receber",
        )


def _contas(prefix, listar, columns, quitar, cancelar, ok_label, ok_msg, cancel_msg, vazio) -> None:
    filtro = st.selectbox("Status", const.STATUS_FIN, key=f"{prefix}_f")
    codigo = const.status_fin_codigo(filtro)
    df = listar(None if codigo == "todos" else codigo)
    if df.empty:
        comp.empty_state(vazio, "Nada para mostrar neste filtro.")
        return

    row = comp.select_row(df, columns, key=f"{prefix}_table_{filtro}")
    if row is None:
        st.caption("Selecione uma conta para quitar ou cancelar.")
        return

    st.caption(f"{row['descricao']} · {fmt.format_brl(row['valor'])}")
    if fmt.codigo(row["status"]) != "Aberto":
        st.caption("Esta conta não está aberta.")
        return

    c1, c2, _ = st.columns([1.2, 1, 1.8])
    if c1.button(ok_label, type="primary", key=f"{prefix}_pay"):
        try:
            quitar(str(row["id"]))
            st.success(ok_msg)
            st.rerun()
        except Exception as e:
            st.error(str(e))
    if c2.button("Cancelar conta", key=f"{prefix}_cancel"):
        try:
            cancelar(str(row["id"]))
            st.warning(cancel_msg)
            st.rerun()
        except Exception as e:
            st.error(str(e))
