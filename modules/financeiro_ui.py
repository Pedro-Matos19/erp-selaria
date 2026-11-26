"""UI — módulo Financeiro."""

from __future__ import annotations

import streamlit as st

from services import financeiro


def render() -> None:
    st.header("Financeiro")
    st.caption("Contas a pagar, a receber e consolidação das operações")

    try:
        resumo = financeiro.resumo_financeiro()
    except Exception as e:
        st.error(f"Erro ao carregar resumo: {e}")
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("A pagar (aberto)", f"R$ {float(resumo['a_pagar']):,.2f}")
    c2.metric("A receber (aberto)", f"R$ {float(resumo['a_receber']):,.2f}")
    c3.metric("Saldo projetado", f"R$ {float(resumo['saldo_projetado']):,.2f}")
    c4.metric("Serviços no mês", f"R$ {float(resumo['servicos_mes']):,.2f}")

    c1, c2, c3 = st.columns(3)
    c1.metric("Vendas no mês", f"R$ {float(resumo['vendas_mes']):,.2f}")
    c2.metric("Compras no mês", f"R$ {float(resumo['compras_mes']):,.2f}")
    c3.metric("Recebido no mês", f"R$ {float(resumo['recebido_mes']):,.2f}")

    tab_pagar, tab_receber = st.tabs(["Contas a pagar", "Contas a receber"])

    with tab_pagar:
        filtro = st.selectbox("Status", ["todos", "aberto", "pago", "cancelado"], key="cp_f")
        df = financeiro.listar_contas_pagar(None if filtro == "todos" else filtro)
        st.dataframe(df, use_container_width=True, hide_index=True)
        abertas = df[df["status"] == "aberto"] if not df.empty else df
        if not abertas.empty:
            opcoes = {
                f"{r['descricao']} — R$ {r['valor']:.2f} (venc. {r['vencimento']})": str(r["id"])
                for _, r in abertas.iterrows()
            }
            escolha = st.selectbox("Quitar conta a pagar", list(opcoes.keys()), key="cp_sel")
            if st.button("Marcar como pago", key="cp_pay"):
                try:
                    financeiro.pagar_conta(opcoes[escolha])
                    st.success("Conta paga")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    with tab_receber:
        filtro = st.selectbox("Status", ["todos", "aberto", "pago", "cancelado"], key="cr_f")
        df = financeiro.listar_contas_receber(None if filtro == "todos" else filtro)
        st.dataframe(df, use_container_width=True, hide_index=True)
        abertas = df[df["status"] == "aberto"] if not df.empty else df
        if not abertas.empty:
            opcoes = {
                f"{r['descricao']} — R$ {r['valor']:.2f} (venc. {r['vencimento']})": str(r["id"])
                for _, r in abertas.iterrows()
            }
            escolha = st.selectbox("Receber conta", list(opcoes.keys()), key="cr_sel")
            if st.button("Marcar como recebido", key="cr_pay"):
                try:
                    financeiro.receber_conta(opcoes[escolha])
                    st.success("Conta recebida")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
