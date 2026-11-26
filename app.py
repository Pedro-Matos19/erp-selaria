"""
Selaria Horizonte — ERP Streamlit (1ª VA)
Sistema de gestão para loja de selaria e arreios.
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
    vendas_ui,
)

st.set_page_config(
    page_title="Selaria Horizonte ERP",
    page_icon="🐴",
    layout="wide",
    initial_sidebar_state="expanded",
)

MODULOS = {
    "Início": "inicio",
    "Cadastro": "cadastro",
    "Compras": "compras",
    "Vendas": "vendas",
    "Estoque": "estoque",
    "Operacional": "operacional",
    "Financeiro": "financeiro",
}


def _inicio(user: dict) -> None:
    st.title("Selaria Horizonte")
    st.subheader("ERP de selaria e arreios para cavalo")
    st.write(
        f"Olá, **{user.get('name', user.get('email'))}**. "
        "Use o menu lateral para navegar entre os módulos."
    )

    st.markdown(
        """
        ### Fluxo operacional
        1. **Cadastro** — clientes, fornecedores e produtos (selas, freios, estribos…)
        2. **Compras** — entrada de mercadoria → atualiza estoque e gera conta a pagar
        3. **Vendas** — saída de mercadoria → baixa estoque e gera conta a receber
        4. **Operacional** — ordens de ajuste/conserto → consome peças e gera receita
        5. **Estoque** — saldos e histórico de movimentações
        6. **Financeiro** — consolidação de contas a pagar/receber

        > Os dados gerados aqui alimentarão o módulo de BI na 2ª VA.
        """
    )

    cols = st.columns(3)
    cols[0].info("Persistência em PostgreSQL (Supabase)")
    cols[1].info("Módulos integrados com regras de negócio")
    cols[2].info("Autenticação Google")


def main() -> None:
    user = auth_utils.require_login()
    if user is None:
        return

    st.sidebar.title("Selaria Horizonte")
    st.sidebar.caption(user.get("email", ""))
    pagina = st.sidebar.radio("Módulos", list(MODULOS.keys()))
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
