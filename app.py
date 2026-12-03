from __future__ import annotations

import streamlit as st

from ui import auth, componentes as comp, estilos
from ui.paginas import (
    cadastro,
    compras,
    estoque,
    financeiro,
    inicio,
    operacional,
    vendas,
)

st.set_page_config(
    page_title="Selaria Dois Irmãos ERP",
    page_icon="🐴",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGINAS = {
    "Cadastro": cadastro.render,
    "Compras": compras.render,
    "Vendas": vendas.render,
    "Estoque": estoque.render,
    "Operacional": operacional.render,
    "Financeiro": financeiro.render,
}

AJUDA_CONFIGURACAO = """
### Como configurar
1. Crie um projeto no [Supabase](https://supabase.com)
2. Em **Project Settings → Database**, copie a connection string (URI)
3. Execute `sql/schema.sql` e depois `sql/seed.sql` no SQL Editor
4. Copie `.streamlit/secrets.toml.example` para `.streamlit/secrets.toml`
   e preencha `DATABASE_URL`
"""


def main() -> None:
    estilos.inject_styles()
    user = auth.require_login()
    if user is None:
        return

    comp.brand_sidebar()
    pagina = comp.render_nav()
    comp.sidebar_user(
        user.get("name", ""),
        user.get("email", ""),
        desenvolvimento=not auth.auth_configured(),
    )
    auth.logout_button()

    try:
        if pagina == "Início":
            inicio.render(user)
        elif pagina in PAGINAS:
            PAGINAS[pagina]()
    except RuntimeError as e:
        if "DATABASE_URL" not in str(e):
            raise
        st.error(str(e))
        st.markdown(AJUDA_CONFIGURACAO)
    except Exception as e:
        st.error(f"Erro ao carregar o módulo: {e}")


if __name__ == "__main__":
    main()
