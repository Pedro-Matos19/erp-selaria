"""Shell visual compartilhado — princípios do briefing stock-manager (não React)."""

from __future__ import annotations

import streamlit as st

_CSS = """
<style>
  /* Densidade ERP + tipografia próxima do PageShell */
  html, body, [class*="css"] { font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif; }
  .block-container { padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1440px; }
  h1 { font-size: 1.5rem !important; font-weight: 600 !important; letter-spacing: -0.02em; margin-bottom: 0.15rem !important; }
  [data-testid="stCaption"] { color: #737373 !important; font-size: 0.875rem !important; line-height: 1.5 !important; }
  [data-testid="stHeader"] { background: #FFFFFF; border-bottom: 1px solid #EBEBEB; }
  [data-testid="stSidebar"] { background: #FAFAFA; border-right: 1px solid #EBEBEB; }
  [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { margin-bottom: 0.15rem; }
  [data-testid="stSidebar"] .stCaption { text-transform: uppercase; letter-spacing: 0.06em; font-size: 0.7rem !important; color: #737373 !important; margin-top: 0.85rem; }
  div[data-testid="stDataFrame"] { border: 1px solid #EBEBEB; border-radius: 0.5rem; overflow: hidden; }
  div[data-testid="stMetric"] {
    background: #FFFFFF; border: 1px solid #EBEBEB; border-radius: 0.5rem;
    padding: 0.75rem 1rem; box-shadow: 0 1px 2px rgba(0,0,0,0.03);
  }
  .sh-page-head { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 0.75rem; margin-bottom: 1.25rem; }
  .sh-page-head .sh-title { font-size: 1.5rem; font-weight: 600; color: #171717; margin: 0; letter-spacing: -0.02em; }
  .sh-page-head .sh-desc { margin: 0.25rem 0 0; color: #737373; font-size: 0.875rem; line-height: 1.5; max-width: 42rem; }
  .sh-empty {
    border: 1px dashed #D4D4D4; border-radius: 0.5rem; padding: 1.75rem 1.25rem;
    text-align: center; background: #FAFAFA; color: #525252;
  }
  .sh-empty strong { display: block; color: #171717; font-size: 1.05rem; margin-bottom: 0.25rem; }
  .sh-brand { font-weight: 600; font-size: 0.95rem; color: #171717; }
  .sh-brand-sub { color: #737373; font-size: 0.75rem; }
  /* Botões densos */
  .stButton > button { min-height: 2.25rem; font-weight: 600; font-size: 0.875rem; border-radius: 0.375rem; }
  .stTabs [data-baseweb="tab"] { font-weight: 600; font-size: 0.875rem; }
</style>
"""


def inject_styles() -> None:
    if st.session_state.get("_sh_css"):
        return
    st.markdown(_CSS, unsafe_allow_html=True)
    st.session_state["_sh_css"] = True


def brand_sidebar(loja: str = "Selaria Horizonte", sub: str = "ERP · arreios e selaria") -> None:
    st.sidebar.markdown(
        f'<div class="sh-brand">{loja}</div>'
        f'<div class="sh-brand-sub">{sub}</div>',
        unsafe_allow_html=True,
    )


def page_header(title: str, description: str = "") -> None:
    desc = f'<p class="sh-desc">{description}</p>' if description else ""
    st.markdown(
        f'<div class="sh-page-head"><div>'
        f'<p class="sh-title">{title}</p>{desc}'
        f"</div></div>",
        unsafe_allow_html=True,
    )


def empty_state(title: str, description: str) -> None:
    st.markdown(
        f'<div class="sh-empty"><strong>{title}</strong>{description}</div>',
        unsafe_allow_html=True,
    )


# Navegação por domínio (briefing: Geral → Vendas → Estoque → Compras → …)
NAV_SECTIONS: list[tuple[str, list[str]]] = [
    ("Geral", ["Início", "Cadastro"]),
    ("Vendas", ["Vendas"]),
    ("Estoque", ["Estoque"]),
    ("Compras", ["Compras"]),
    ("Operacional", ["Operacional"]),
    ("Financeiro", ["Financeiro"]),
]


def render_nav(current: str | None = None) -> str:
    if "pagina" not in st.session_state:
        st.session_state.pagina = current or "Início"

    for section, pages in NAV_SECTIONS:
        st.sidebar.caption(section)
        for page in pages:
            selected = st.session_state.pagina == page
            if st.sidebar.button(
                page,
                key=f"nav_{page}",
                use_container_width=True,
                type="primary" if selected else "secondary",
            ):
                st.session_state.pagina = page
                st.rerun()

    return st.session_state.pagina
