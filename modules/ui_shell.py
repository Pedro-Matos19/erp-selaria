"""Shell visual compartilhado — princípios do briefing stock-manager (não React)."""

from __future__ import annotations

import html
from collections import Counter

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

_CSS = """
<style>
  html, body, [class*="css"] { font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif; }

  /* Main: padding e largura consistentes */
  .block-container {
    padding-top: 2rem !important;
    padding-bottom: 3rem !important;
    padding-left: 2.25rem !important;
    padding-right: 2.25rem !important;
    max-width: 1280px !important;
  }
  /* iframe do loader não deve ocupar espaço */
  iframe[height="0"], iframe[height="0px"] {
    display: none !important; position: absolute !important; height: 0 !important;
  }

  h1 { font-size: 1.5rem !important; font-weight: 600 !important; letter-spacing: -0.02em; margin-bottom: 0.15rem !important; }
  [data-testid="stCaption"] { color: #737373 !important; font-size: 0.875rem !important; line-height: 1.5 !important; }
  [data-testid="stHeader"] { background: #FFFFFF; border-bottom: 1px solid #EBEBEB; }

  /* Sidebar alinhada */
  [data-testid="stSidebar"] {
    background: #FAFAFA;
    border-right: 1px solid #EBEBEB;
    overflow-x: hidden !important;
  }
  [data-testid="stSidebar"] > div:first-child {
    width: 100% !important;
    padding-left: 1rem !important;
    padding-right: 1rem !important;
  }
  [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { margin-bottom: 0.15rem; }
  [data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.3rem !important; }
  [data-testid="stSidebar"] .stButton { width: 100%; margin: 0 !important; }
  [data-testid="stSidebar"] .stButton > button {
    width: 100% !important;
    justify-content: flex-start !important;
    text-align: left !important;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    box-sizing: border-box;
  }

  /* Colunas: gap uniforme e alinhamento */
  [data-testid="stHorizontalBlock"] {
    align-items: flex-end !important;
    gap: 0.75rem !important;
  }
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    min-width: 0 !important;
  }

  /* Inputs e botões da mesma altura na toolbar */
  .stSelectbox, .stTextInput, .stNumberInput, .stDateInput { margin-bottom: 0 !important; }
  div[data-testid="stDataFrame"] {
    border: 1px solid #EBEBEB; border-radius: 0.5rem; overflow: hidden;
    margin-top: 0.5rem; margin-bottom: 1rem;
  }
  div[data-testid="stMetric"] {
    background: #FFFFFF; border: 1px solid #EBEBEB; border-radius: 0.5rem;
    padding: 0.75rem 1rem; box-shadow: 0 1px 2px rgba(0,0,0,0.03);
  }

  .sh-page-head {
    display: block;
    margin: 0 0 1rem 0;
    padding: 0;
  }
  .sh-page-head .sh-title {
    font-size: 1.5rem; font-weight: 600; color: #171717;
    margin: 0; letter-spacing: -0.02em; line-height: 1.25;
  }
  .sh-page-head .sh-desc {
    margin: 0.35rem 0 0; color: #737373; font-size: 0.875rem;
    line-height: 1.5; max-width: 42rem;
  }
  .sh-empty {
    border: 1px dashed #D4D4D4; border-radius: 0.5rem; padding: 1.75rem 1.25rem;
    text-align: center; background: #FAFAFA; color: #525252;
  }
  .sh-empty strong { display: block; color: #171717; font-size: 1.05rem; margin-bottom: 0.25rem; }
  .sh-brand { font-weight: 600; font-size: 0.95rem; color: #171717; margin: 0; }
  .sh-brand-sub { color: #737373; font-size: 0.75rem; margin: 0.15rem 0 0.75rem; }

  .stButton > button {
    min-height: 2.4rem; height: 2.4rem; font-weight: 600;
    font-size: 0.875rem; border-radius: 0.375rem;
  }
  .stTabs [data-baseweb="tab"] { font-weight: 600; font-size: 0.875rem; padding-left: 0.25rem; padding-right: 0.25rem; }
  .stTabs [data-baseweb="tab-panel"] { padding-top: 1rem !important; }

  /* Label + controle: espaçamento estável */
  [data-testid="stWidgetLabel"] { margin-bottom: 0.25rem !important; }

  .sh-metrics {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 0.75rem;
    margin: 0 0 1rem;
  }
  .sh-metric {
    background: #FFFFFF;
    border: 1px solid #EBEBEB;
    border-radius: 0.5rem;
    padding: 0.75rem 1rem;
    min-width: 0;
  }
  .sh-metric span {
    display: block;
    color: #737373;
    font-size: 0.8rem;
    line-height: 1.3;
  }
  .sh-metric strong {
    display: block;
    margin-top: 0.3rem;
    color: #171717;
    font-size: 1.2rem;
    font-weight: 600;
    letter-spacing: -0.02em;
    line-height: 1.25;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  .sh-metric-negative strong { color: #B91C1C; }
  .sh-metric-alert strong { color: #A16207; }
  .sh-total {
    margin: 0.35rem 0 0.85rem;
    color: #171717;
    font-size: 0.95rem;
  }
  .sh-total strong {
    font-size: 1.15rem;
    font-variant-numeric: tabular-nums;
  }
  .sh-side-rule {
    border: 0;
    border-top: 1px solid #EBEBEB;
    margin: 1.25rem 0 0.75rem;
  }
  .sh-user {
    font-weight: 600;
    font-size: 0.85rem;
    color: #171717;
    margin: 0;
  }
  .sh-user-mail {
    color: #737373;
    font-size: 0.75rem;
    margin: 0.15rem 0 0.35rem;
  }
  @media (max-width: 1100px) {
    .sh-metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
</style>
"""

_LOADER_HTML = """
<style>
  #sh-page-loader {
    position: fixed; inset: 0; z-index: 99999;
    display: none; align-items: center; justify-content: center;
    background: rgba(250, 250, 250, 0.94);
    backdrop-filter: blur(2px);
    flex-direction: column; gap: 0.85rem;
    font-family: ui-sans-serif, system-ui, sans-serif;
  }
  #sh-page-loader.sh-show { display: flex; }
  #sh-page-loader .sh-spin {
    width: 36px; height: 36px; border-radius: 50%;
    border: 3px solid #E5E5E5; border-top-color: #1A1A1A;
    animation: sh-spin 0.7s linear infinite;
  }
  #sh-page-loader .sh-load-label {
    color: #404040; font-size: 0.875rem; font-weight: 600; letter-spacing: 0.02em;
  }
  @keyframes sh-spin { to { transform: rotate(360deg); } }
  @media (prefers-reduced-motion: reduce) {
    #sh-page-loader .sh-spin { animation: none; }
  }
</style>
<div id="sh-page-loader" aria-live="polite" aria-busy="true">
  <div class="sh-spin"></div>
  <div class="sh-load-label">Carregando…</div>
</div>
<script>
(function () {
  // sobe o overlay pro documento pai (Streamlit iframe)
  var doc = window.parent && window.parent.document ? window.parent.document : document;
  var existing = doc.getElementById("sh-page-loader");
  if (existing) existing.remove();

  var loader = document.getElementById("sh-page-loader");
  if (!loader) return;
  doc.body.appendChild(loader);

  function show() { loader.classList.add("sh-show"); }
  function hide() { loader.classList.remove("sh-show"); }

  var obs = new MutationObserver(function () { setTimeout(hide, 140); });
  var root = doc.querySelector("[data-testid='stAppViewContainer']") || doc.body;
  obs.observe(root, { childList: true, subtree: true });

  doc.addEventListener("click", function (e) {
    var t = e.target;
    if (!t || !t.closest) return;
    var btn = t.closest("[data-testid='stSidebar'] button");
    if (btn) show();
  }, true);

  if (window.parent.sessionStorage.getItem("sh_nav_loading") === "1") {
    show();
    window.parent.sessionStorage.removeItem("sh_nav_loading");
    setTimeout(hide, 500);
  }
})();
</script>
"""


def inject_styles() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)
    # components.html permite <script>; markdown do Streamlit sanitiza e vaza o texto
    components.html(_LOADER_HTML, height=0, scrolling=False)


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
        f'<div class="sh-empty"><strong>{html.escape(title)}</strong>{html.escape(description)}</div>',
        unsafe_allow_html=True,
    )


def sidebar_user(nome: str, email: str, desenvolvimento: bool) -> None:
    nome = (nome or "").strip()
    email = (email or "").strip()
    bloco = '<hr class="sh-side-rule">'
    if nome and nome != email:
        bloco += f'<p class="sh-user">{_plain(nome)}</p>'
    if email:
        bloco += f'<p class="sh-user-mail">{_plain(email)}</p>'
    st.sidebar.markdown(bloco, unsafe_allow_html=True)
    if desenvolvimento:
        st.sidebar.caption("Modo desenvolvimento · Auth Google off")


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


SITUACAO = ("Ativos", "Todos", "Inativos")
STATUS_MOV = ("Todos", "Rascunho", "Confirmada", "Cancelada")
STATUS_OS = ("Todos", "Aberta", "Em andamento", "Finalizada", "Cancelada")
STATUS_FIN = ("Todos", "Aberto", "Pago", "Cancelado")

_SITUACAO = {"Ativos": "ativos", "Todos": "todos", "Inativos": "inativos"}
_STATUS_MOV = {
    "Todos": "todos",
    "Rascunho": "rascunho",
    "Confirmada": "confirmada",
    "Cancelada": "cancelada",
}
_STATUS_OS = {
    "Todos": "todos",
    "Aberta": "aberta",
    "Em andamento": "em_andamento",
    "Finalizada": "finalizada",
    "Cancelada": "cancelada",
}
_STATUS_FIN = {
    "Todos": "todos",
    "Aberto": "aberto",
    "Pago": "pago",
    "Cancelado": "cancelado",
}

CATEGORIA_LABEL = {
    "sela": "Sela",
    "freio": "Freio",
    "estribo": "Estribo",
    "cabecada": "Cabeçada",
    "manta": "Manta",
    "acessorio": "Acessório",
    "peca_reparo": "Peça de reparo",
}
TIPO_SERVICO_LABEL = {
    "ajuste": "Ajuste",
    "conserto": "Conserto",
    "reforma": "Reforma",
    "outro": "Outro",
}
_STATUS_LABEL = {
    "rascunho": "Rascunho",
    "confirmada": "Confirmada",
    "cancelada": "Cancelada",
    "aberta": "Aberta",
    "em_andamento": "Em andamento",
    "finalizada": "Finalizada",
    "aberto": "Aberto",
    "pago": "Pago",
    "cancelado": "Cancelado",
}
_MOVIMENTO_LABEL = {"entrada": "Entrada", "saida": "Saída"}
_ORIGEM_LABEL = {
    "compra": "Compra",
    "venda": "Venda",
    "ordem_servico": "Ordem de serviço",
    "ajuste_manual": "Ajuste manual",
}
_CODE_MAPS = {
    "status": _STATUS_LABEL,
    "categoria": CATEGORIA_LABEL,
    "tipo_servico": TIPO_SERVICO_LABEL,
    "movimento": _MOVIMENTO_LABEL,
    "origem": _ORIGEM_LABEL,
}

COLS_PESSOA = [
    ("nome", "Nome", "text"),
    ("documento", "Documento", "text"),
    ("telefone", "Telefone", "text"),
    ("email", "E-mail", "text"),
    ("endereco", "Endereço", "text"),
    ("ativo", "Ativo", "bool"),
]
COLS_PRODUTO = [
    ("nome", "Nome", "text"),
    ("categoria", "Categoria", "categoria"),
    ("unidade", "Unidade", "text"),
    ("preco_custo", "Preço de custo", "money"),
    ("preco_venda", "Preço de venda", "money"),
    ("estoque_atual", "Estoque", "qty"),
    ("estoque_minimo", "Mínimo", "qty"),
    ("ativo", "Ativo", "bool"),
]
COLS_COMPRA = [
    ("numero", "Número", "text"),
    ("fornecedor", "Fornecedor", "text"),
    ("status", "Status", "status"),
    ("data_compra", "Data", "date"),
    ("valor_total", "Total", "money"),
    ("observacoes", "Observações", "text"),
]
COLS_VENDA = [
    ("numero", "Número", "text"),
    ("cliente", "Cliente", "text"),
    ("status", "Status", "status"),
    ("data_venda", "Data", "date"),
    ("valor_total", "Total", "money"),
    ("observacoes", "Observações", "text"),
]
COLS_OS = [
    ("numero", "Número", "text"),
    ("cliente", "Cliente", "text"),
    ("tipo_servico", "Serviço", "tipo_servico"),
    ("status", "Status", "status"),
    ("data_abertura", "Abertura", "date"),
    ("data_finalizacao", "Finalização", "date"),
    ("valor_total", "Total", "money"),
]
COLS_OS_HOME = [
    ("numero", "Número", "text"),
    ("cliente", "Cliente", "text"),
    ("tipo_servico", "Serviço", "tipo_servico"),
    ("status", "Status", "status"),
    ("data_abertura", "Abertura", "date"),
    ("valor_total", "Total", "money"),
]
COLS_SALDO = [
    ("nome", "Produto", "text"),
    ("categoria", "Categoria", "categoria"),
    ("unidade", "Unidade", "text"),
    ("estoque_atual", "Estoque", "qty"),
    ("estoque_minimo", "Mínimo", "qty"),
    ("abaixo_minimo", "Abaixo do mínimo", "bool"),
    ("preco_custo", "Preço de custo", "money"),
    ("preco_venda", "Preço de venda", "money"),
]
COLS_SALDO_HOME = [
    ("nome", "Produto", "text"),
    ("categoria", "Categoria", "categoria"),
    ("estoque_atual", "Estoque", "qty"),
    ("estoque_minimo", "Mínimo", "qty"),
]
COLS_HIST = [
    ("created_at", "Quando", "datetime"),
    ("produto", "Produto", "text"),
    ("tipo", "Movimento", "movimento"),
    ("origem", "Origem", "origem"),
    ("quantidade", "Quantidade", "qty"),
    ("saldo_apos", "Saldo depois", "qty"),
    ("observacao", "Observação", "text"),
    ("usuario_email", "Usuário", "text"),
]
COLS_PAGAR = [
    ("descricao", "Descrição", "text"),
    ("fornecedor", "Fornecedor", "text"),
    ("compra", "Compra", "text"),
    ("valor", "Valor", "money"),
    ("vencimento", "Vencimento", "date"),
    ("status", "Status", "status"),
    ("data_pagamento", "Pagamento", "date"),
]
COLS_RECEBER = [
    ("descricao", "Descrição", "text"),
    ("cliente", "Cliente", "text"),
    ("venda", "Venda", "text"),
    ("ordem_servico", "Ordem de serviço", "text"),
    ("valor", "Valor", "money"),
    ("vencimento", "Vencimento", "date"),
    ("status", "Status", "status"),
    ("data_recebimento", "Recebimento", "date"),
]
COLS_ITEM = [
    ("produto", "Produto", "text"),
    ("quantidade", "Qtd", "qty"),
    ("preco_unitario", "Preço unitário", "money"),
    ("subtotal", "Subtotal", "money"),
]


def situacao_codigo(label: str) -> str:
    return _SITUACAO[label]


def status_mov_codigo(label: str) -> str:
    return _STATUS_MOV[label]


def status_os_codigo(label: str) -> str:
    return _STATUS_OS[label]


def status_fin_codigo(label: str) -> str:
    return _STATUS_FIN[label]


def labels_de(codigos: list[str], mapping: dict[str, str]) -> list[str]:
    return [mapping.get(str(c), str(c)) for c in codigos]


def codigo_de(label: str, mapping: dict[str, str]) -> str:
    inverso = {v: k for k, v in mapping.items()}
    return inverso.get(label, label)


def mapa_rotulos(pares: list[tuple[str, str]]) -> dict[str, str]:
    contagem = Counter(rotulo for rotulo, _ in pares)
    vistos: Counter[str] = Counter()
    mapa: dict[str, str] = {}
    for rotulo, ident in pares:
        if contagem[rotulo] > 1:
            vistos[rotulo] += 1
            rotulo = f"{rotulo} ({vistos[rotulo]})"
        mapa[rotulo] = ident
    return mapa


def rotulo_produto(nome: str, estoque, unidade: str | None) -> str:
    return f"{nome} · {format_qty(estoque)} {unidade or 'UN'}"


def format_brl(value) -> str:
    if _is_blank(value):
        return ""
    numero = float(value)
    sinal = "-" if numero < 0 else ""
    inteiro, frac = f"{abs(numero):.2f}".split(".")
    milhar = f"{int(inteiro):,}".replace(",", ".")
    return f"{sinal}R$ {milhar},{frac}"


def format_qty(value) -> str:
    if _is_blank(value):
        return ""
    numero = float(value)
    if abs(numero - round(numero)) < 1e-9:
        return str(int(round(numero)))
    texto = f"{numero:.3f}".rstrip("0").rstrip(".")
    return texto.replace(".", ",")


def format_date(value) -> str:
    if _is_blank(value):
        return ""
    if hasattr(value, "strftime"):
        return value.strftime("%d/%m/%Y")
    texto = str(value)[:10]
    if len(texto) == 10 and texto[4] == "-" and texto[7] == "-":
        ano, mes, dia = texto.split("-")
        return f"{dia}/{mes}/{ano}"
    return str(value)


def format_datetime(value) -> str:
    if _is_blank(value):
        return ""
    if hasattr(value, "strftime"):
        return value.strftime("%d/%m/%Y %H:%M")
    texto = str(value).replace("T", " ")
    if len(texto) >= 16 and texto[4] == "-" and texto[7] == "-":
        ano, mes, dia = texto[:10].split("-")
        return f"{dia}/{mes}/{ano} {texto[11:16]}"
    return format_date(value)


def _is_blank(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() in {"", "None", "nan", "NaN", "NaT"}
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _format_cell(value, kind: str) -> str:
    if kind == "money":
        return format_brl(value)
    if kind == "qty":
        return format_qty(value)
    if kind == "date":
        return format_date(value)
    if kind == "datetime":
        return format_datetime(value)
    if kind == "bool":
        if _is_blank(value):
            return ""
        return "Sim" if bool(value) else "Não"
    if kind in _CODE_MAPS:
        if _is_blank(value):
            return ""
        codigo = str(value)
        mapa = _CODE_MAPS[kind]
        if codigo in mapa:
            return mapa[codigo]
        return codigo.replace("_", " ").title()
    if _is_blank(value):
        return ""
    return str(value)


def present(df: pd.DataFrame, columns: list[tuple[str, str, str]]) -> pd.DataFrame:
    dados: dict[str, list[str]] = {}
    for field, label, kind in columns:
        if field not in df.columns:
            continue
        dados[label] = [_format_cell(v, kind) for v in df[field].tolist()]
    return pd.DataFrame(dados)


def show_frame(df: pd.DataFrame, columns: list[tuple[str, str, str]]) -> None:
    if df is None or df.empty:
        return
    st.dataframe(present(df, columns), use_container_width=True, hide_index=True)


def select_row(df: pd.DataFrame, columns: list[tuple[str, str, str]], key: str):
    src = df.reset_index(drop=True)
    event = st.dataframe(
        present(src, columns),
        use_container_width=True,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key=key,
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


def codigo(value) -> str:
    if _is_blank(value):
        return ""
    return str(value)


def texto(value) -> str:
    if _is_blank(value):
        return ""
    return str(value)


def legenda(value, kind: str) -> str:
    return _format_cell(value, kind)


NAV_PAGES: list[str] = [
    "Início",
    "Cadastro",
    "Compras",
    "Vendas",
    "Operacional",
    "Estoque",
    "Financeiro",
]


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
