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

st.set_page_config(
    page_title="Selaria Horizonte ERP",
    page_icon="🐴",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _inicio(user: dict) -> None:
    ui_shell.page_header(
        "Início",
        "Fluxo operacional da selaria — cadastro, compras, vendas, OS, estoque e financeiro.",
    )
    st.write(
        f"Olá, **{user.get('name', user.get('email'))}**. "
        "Use o menu lateral para navegar entre os módulos."
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Persistência", "PostgreSQL")
        st.caption("Supabase")
    with c2:
        st.metric("Integração", "Módulos")
        st.caption("Estoque + financeiro na mesma transação")
    with c3:
        st.metric("Auth", "Google / Dev")
        st.caption(user.get("email", ""))

    st.markdown(
        """
        **Demonstração sugerida**
        1. **Cadastro** — conferir produtos do seed  
        2. **Compras** — nova compra → confirmar → estoque sobe / a pagar  
        3. **Vendas** — nova venda → confirmar → estoque desce / a receber  
        4. **Operacional** — abrir OS com peças → finalizar  
        5. **Estoque** — saldos e histórico  
        6. **Financeiro** — quitar/receber e ver consolidação  
        """
    )


def main() -> None:
    ui_shell.inject_styles()
    user = auth_utils.require_login()
    if user is None:
        return

    ui_shell.brand_sidebar()
    st.sidebar.caption(user.get("email", ""))
    pagina = ui_shell.render_nav()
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
