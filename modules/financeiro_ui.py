"""UI — módulo Financeiro."""

from __future__ import annotations

import streamlit as st

from modules import ui_shell
from services import financeiro


def render() -> None:
    ui_shell.page_header(
        "Financeiro",
        "Contas a pagar, contas a receber e o fechamento do mês.",
    )

    try:
        resumo = financeiro.resumo_financeiro()
    except Exception as e:
        st.error(f"Erro ao carregar resumo: {e}")
        return

    saldo = float(resumo["saldo_projetado"])
    ui_shell.metric_cards(
        [
            ("A pagar", ui_shell.format_brl(resumo["a_pagar"]), "default"),
            ("A receber", ui_shell.format_brl(resumo["a_receber"]), "default"),
            ("Saldo projetado", ui_shell.format_brl(saldo), "negative" if saldo < 0 else "default"),
            ("Serviços no mês", ui_shell.format_brl(resumo["servicos_mes"]), "default"),
            ("Vendas no mês", ui_shell.format_brl(resumo["vendas_mes"]), "default"),
            ("Compras no mês", ui_shell.format_brl(resumo["compras_mes"]), "default"),
            ("Recebido no mês", ui_shell.format_brl(resumo["recebido_mes"]), "default"),
        ]
    )

    tab_pagar, tab_receber = st.tabs(["Contas a pagar", "Contas a receber"])

    with tab_pagar:
        _contas(
            "pagar",
            financeiro.listar_contas_pagar,
            ui_shell.COLS_PAGAR,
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
            ui_shell.COLS_RECEBER,
            financeiro.receber_conta,
            financeiro.cancelar_conta_receber,
            "Marcar como recebido",
            "Conta recebida.",
            "Conta a receber cancelada.",
            "Nenhuma conta a receber",
        )


def _contas(prefix, listar, columns, quitar, cancelar, ok_label, ok_msg, cancel_msg, vazio) -> None:
    filtro = st.selectbox("Status", ui_shell.STATUS_FIN, key=f"{prefix}_f")
    codigo = ui_shell.status_fin_codigo(filtro)
    df = listar(None if codigo == "todos" else codigo)
    if df.empty:
        ui_shell.empty_state(vazio, "Nada para mostrar neste filtro.")
        return

    row = ui_shell.select_row(df, columns, key=f"{prefix}_table_{filtro}")
    if row is None:
        st.caption("Selecione uma conta para quitar ou cancelar.")
        return

    st.caption(f"{row['descricao']} · {ui_shell.format_brl(row['valor'])}")
    if ui_shell.codigo(row["status"]) != "aberto":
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
