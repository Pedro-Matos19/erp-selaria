from __future__ import annotations

import html

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from ui.constantes import NAV_PAGES
from ui.formatacao import format_brl, format_qty, present


def brand_sidebar(
    loja: str = "Selaria Horizonte", sub: str = "Arreios e selaria", iniciais: str = "SH"
) -> None:
    st.sidebar.markdown(
        f'<div class="sh-brand"><div class="sh-mark" aria-hidden="true">{html.escape(iniciais)}</div>'
        f'<div><div class="sh-brand-name">{html.escape(loja)}</div>'
        f'<div class="sh-brand-sub">{html.escape(sub)}</div></div></div>',
        unsafe_allow_html=True,
    )


def page_header(title: str, description: str = "") -> None:
    desc = f'<p class="sh-desc">{html.escape(description)}</p>' if description else ""
    st.markdown(
        f'<div class="sh-page-head"><div>'
        f'<p class="sh-title">{html.escape(title)}</p>{desc}'
        f"</div></div>",
        unsafe_allow_html=True,
    )


def empty_state(title: str, description: str) -> None:
    st.markdown(
        f'<div class="sh-empty"><strong>{html.escape(title)}</strong>{html.escape(description)}</div>',
        unsafe_allow_html=True,
    )


def section_title(title: str, count: int | None = None) -> None:
    badge = f' <span class="sh-count">{count}</span>' if count is not None else ""
    st.markdown(
        f'<div class="sh-section">{html.escape(title)}{badge}</div>',
        unsafe_allow_html=True,
    )


def summary_card(
    key: str, label: str, value: str, tone: str, action: str, target: str
) -> None:
    """Cartão do início: rótulo, número e um atalho para o módulo."""
    tone_cls = "" if tone == "default" else f" sh-card-{tone}"
    with st.container(border=True, key=f"shcard_{key}"):
        st.markdown(
            f'<div class="sh-card{tone_cls}"><span class="sh-card-label">{html.escape(label)}</span>'
            f'<strong class="sh-card-value">{html.escape(value)}</strong></div>',
            unsafe_allow_html=True,
        )
        if st.button(action, type="tertiary", key=f"shbtn_{key}"):
            go(target)


def sidebar_user(nome: str, email: str, desenvolvimento: bool) -> None:
    nome = (nome or "").strip()
    email = (email or "").strip()
    bloco = '<hr class="sh-side-rule">'
    if nome and nome != email:
        bloco += f'<div class="sh-user">{_plain(nome)}</div>'
    if email:
        bloco += f'<div class="sh-user-mail">{_plain(email)}</div>'
    st.sidebar.markdown(bloco, unsafe_allow_html=True)
    if desenvolvimento:
        st.sidebar.caption("Modo de desenvolvimento: login com Google desligado.")


def _plain(text: str) -> str:
    return html.escape(text).replace("@", "&#64;")


def go(page: str) -> None:
    st.session_state.pagina = page
    st.rerun()


def metric_cards(items: list[tuple[str, str, str]]) -> None:
    cards = []
    for label, value, tone in items:
        cls = "sh-metric" if tone == "default" else f"sh-metric sh-metric-{tone}"
        cards.append(
            f'<div class="{cls}"><span>{html.escape(label)}</span>'
            f"<strong>{html.escape(value)}</strong></div>"
        )
    st.markdown(f'<div class="sh-metrics">{"".join(cards)}</div>', unsafe_allow_html=True)


def _column_config(columns: list[tuple[str, str, str]]) -> dict:
    return {
        label: st.column_config.ImageColumn(label, width="small")
        for _, label, kind in columns
        if kind == "image"
    }


def show_frame(df: pd.DataFrame, columns: list[tuple[str, str, str]]) -> None:
    if df is None or df.empty:
        return
    st.dataframe(
        present(df, columns),
        use_container_width=True,
        hide_index=True,
        column_config=_column_config(columns),
    )


def select_row(
    df: pd.DataFrame,
    columns: list[tuple[str, str, str]],
    key: str,
    height: int | str = "auto",
):
    src = df.reset_index(drop=True)
    event = st.dataframe(
        present(src, columns),
        use_container_width=True,
        hide_index=True,
        column_config=_column_config(columns),
        on_select="rerun",
        selection_mode="single-row",
        key=key,
        height=height,
    )
    rows = []
    if event is not None and getattr(event, "selection", None) is not None:
        rows = list(event.selection.rows or [])
    if not rows:
        return None
    idx = int(rows[0])
    if idx < 0 or idx >= len(src):
        return None
    return src.iloc[idx]


def render_linhas(state_key: str, key_prefix: str, rotulo_total: str = "Total") -> float:
    itens = list(st.session_state.get(state_key) or [])
    if not itens:
        st.caption("Nenhum item ainda.")
    for i, item in enumerate(itens):
        nome = str(item.get("produto") or "Item")
        c1, c2, c3, c4 = st.columns([4, 1.1, 1.6, 1.3], vertical_alignment="center")
        c1.write(nome)
        c2.write(format_qty(item.get("quantidade")))
        c3.write(format_brl(item.get("preco_unitario")))
        if c4.button("Remover", key=f"{key_prefix}_rm_{i}", use_container_width=True):
            st.session_state[state_key].pop(i)
            st.rerun(scope="fragment")
    total = sum(float(i["quantidade"]) * float(i["preco_unitario"]) for i in itens)
    st.markdown(
        f'<p class="sh-total">{html.escape(rotulo_total)} '
        f"<strong>{html.escape(format_brl(total))}</strong></p>",
        unsafe_allow_html=True,
    )
    return total


def render_nav(current: str | None = None) -> str:
    if "pagina" not in st.session_state:
        st.session_state.pagina = current or "Início"

    for page in NAV_PAGES:
        selected = st.session_state.pagina == page
        if st.sidebar.button(
            page,
            key=f"nav_{page}",
            use_container_width=True,
            type="primary" if selected else "secondary",
        ):
            if st.session_state.pagina != page:
                st.session_state.pagina = page
                components.html(
                    "<script>window.parent.sessionStorage.setItem('sh_nav_loading','1');</script>",
                    height=0,
                )
            st.rerun()

    return st.session_state.pagina
