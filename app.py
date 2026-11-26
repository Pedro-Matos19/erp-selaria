"""
Selaria Horizonte — ERP Streamlit (1ª VA)
Shell visual alinhado ao briefing FRONT do stock-manager.
"""

from __future__ import annotations

import streamlit as st

from modules import (
    auth_utils,
    cadastro_ui,
    compras_ui,
    estoque_ui,
    financeiro_ui,
    operacional_ui,
    ui_shell,
    vendas_ui,
)
from services import estoque, financeiro, operacional

st.set_page_config(
    page_title="Selaria Horizonte ERP",
    page_icon="🐴",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _inicio(user: dict) -> None:
    ui_shell.page_header(
        "Início",
        "O que precisa de atenção agora na selaria.",
    )
    nome = user.get("name") or user.get("email")
    st.write(f"Olá, **{nome}**.")

    resumo = financeiro.resumo_financeiro()
    baixos = estoque.listar_saldos(abaixo_minimo=True)
    ordens = operacional.listar_ordens()
    abertas = ordens.iloc[0:0]
    if not ordens.empty:
        abertas = ordens[ordens["status"].astype(str).isin(["aberta", "em_andamento"])]

    n_os = int(len(abertas))
    n_min = 0 if baixos.empty else int(len(baixos))
    ui_shell.metric_cards(
        [
            ("Ordens em aberto", str(n_os), "alert" if n_os else "default"),
            ("Abaixo do mínimo", str(n_min), "alert" if n_min else "default"),
            ("A pagar", ui_shell.format_brl(resumo["a_pagar"]), "default"),
            ("A receber", ui_shell.format_brl(resumo["a_receber"]), "default"),
        ]
    )

    c1, c2, c3, c4 = st.columns(4)
    if c1.button("Ver ordens", use_container_width=True):
        ui_shell.go("Operacional")
    if c2.button("Ver estoque", use_container_width=True):
        ui_shell.go("Estoque")
    if c3.button("Ver a pagar", use_container_width=True):
        ui_shell.go("Financeiro")
    if c4.button("Ver a receber", use_container_width=True):
        ui_shell.go("Financeiro")

    if abertas.empty and baixos.empty:
        st.caption("Nenhuma ordem aberta e nenhum produto abaixo do mínimo.")
        return

    if not abertas.empty:
        st.markdown("**Ordens em aberto**")
        ui_shell.show_frame(abertas, ui_shell.COLS_OS_HOME)
    if not baixos.empty:
        st.markdown("**Abaixo do mínimo**")
        ui_shell.show_frame(baixos, ui_shell.COLS_SALDO_HOME)


def main() -> None:
    ui_shell.inject_styles()
    user = auth_utils.require_login()
    if user is None:
        return

    ui_shell.brand_sidebar()
    pagina = ui_shell.render_nav()
    ui_shell.sidebar_user(
        user.get("name", ""),
        user.get("email", ""),
        desenvolvimento=not auth_utils.auth_configured(),
    )
    auth_utils.logout_button()

    try:
        if pagina == "Início":
            _inicio(user)
        elif pagina == "Cadastro":
            cadastro_ui.render()
        elif pagina == "Compras":
            compras_ui.render()
        elif pagina == "Vendas":
            vendas_ui.render()
        elif pagina == "Estoque":
            estoque_ui.render()
        elif pagina == "Operacional":
            operacional_ui.render()
        elif pagina == "Financeiro":
            financeiro_ui.render()
    except RuntimeError as e:
        if "DATABASE_URL" in str(e):
            st.error(str(e))
            st.markdown(
                """
                ### Como configurar
                1. Crie um projeto no [Supabase](https://supabase.com)
                2. Em **Project Settings → Database**, copie a connection string (URI)
                3. Execute `sql/schema.sql` e depois `sql/seed.sql` no SQL Editor
                4. Copie `.streamlit/secrets.toml.example` para `.streamlit/secrets.toml`
                   e preencha `DATABASE_URL`
                """
            )
        else:
            raise
    except Exception as e:
        st.error(f"Erro ao carregar o módulo: {e}")


if __name__ == "__main__":
    main()
