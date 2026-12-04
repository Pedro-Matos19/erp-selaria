from __future__ import annotations

import json

import streamlit as st
import streamlit.components.v1 as components

# Paleta "selaria" (tema escuro azul-marinho): fundo tinta-marinho, sola (conhaque)
# nos botões, latão das ferragens e o pesponto (costura) como elemento de assinatura.
_CSS = """
<style>
  :root {
    --sh-couro: #080C15;
    --sh-couro-2: #141C2B;
    --sh-sola: #B4692C;
    --sh-sola-escura: #9A5824;
    --sh-sola-clara: #E3A86C;
    --sh-latao: #C9A24A;
    --sh-fundo: #0D1320;
    --sh-papel: #151D2C;
    --sh-costura: #253247;
    --sh-tinta: #E7EBF2;
    --sh-gasto: #8D99AE;
    --sh-alerta: #E2BC5E;
    --sh-negativo: #F07C72;
    --sh-slab: 'Zilla Slab', Georgia, serif;
    --sh-sans: 'IBM Plex Sans', ui-sans-serif, system-ui, sans-serif;
    --sh-pesponto-h: repeating-linear-gradient(90deg, currentColor 0 9px, transparent 9px 15px);
  }

  .block-container {
    padding-top: 2.25rem !important;
    padding-bottom: 3rem !important;
    padding-left: 2.5rem !important;
    padding-right: 2.5rem !important;
    max-width: 1280px !important;
  }
  @media (max-width: 640px) {
    .block-container { padding-left: 1rem !important; padding-right: 1rem !important; }
  }
  iframe[height="0"], iframe[height="0px"] {
    display: none !important; position: absolute !important; height: 0 !important;
  }

  [data-testid="stHeader"] { background: var(--sh-fundo); }
  [data-testid="stCaption"] { color: var(--sh-gasto) !important; font-size: 0.875rem !important; line-height: 1.5 !important; }

  /* ---------- Barra lateral: couro com pesponto de latão na borda ---------- */
  [data-testid="stSidebar"] { overflow-x: hidden !important; }
  [data-testid="stSidebar"]::after {
    content: ""; position: absolute; top: 0; bottom: 0; right: 7px; width: 2px;
    background: repeating-linear-gradient(180deg, var(--sh-latao) 0 8px, transparent 8px 14px);
    opacity: 0.55; pointer-events: none;
  }
  [data-testid="stSidebar"] > div:first-child {
    width: 100% !important;
    padding-left: 1rem !important;
    padding-right: 1.4rem !important;
  }
  [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { margin-bottom: 0.15rem; }
  [data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.2rem !important; }
  [data-testid="stSidebar"] .stButton { width: 100%; margin: 0 !important; }
  [data-testid="stSidebar"] .stButton > button {
    position: relative;
    width: 100% !important;
    justify-content: flex-start !important;
    text-align: left !important;
    padding-left: 0.95rem !important;
    background: transparent !important;
    border: 0 !important;
    box-shadow: none !important;
    color: #AEB8C9 !important;
    font-weight: 500 !important;
    font-size: 0.925rem !important;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    box-sizing: border-box;
  }
  [data-testid="stSidebar"] .stButton > button > div,
  [data-testid="stSidebar"] .stButton > button [data-testid="stMarkdownContainer"] {
    justify-content: flex-start !important; text-align: left !important; width: 100%;
  }
  [data-testid="stSidebar"] .stButton > button:hover {
    background: var(--sh-couro-2) !important; color: #F1F4F9 !important;
  }
  [data-testid="stSidebar"] .stButton > button:focus-visible {
    outline: 2px solid var(--sh-latao) !important; outline-offset: 1px;
  }
  [data-testid="stSidebar"] [data-testid="stBaseButton-primary"] {
    background: var(--sh-couro-2) !important; color: #FFFFFF !important; font-weight: 600 !important;
  }
  [data-testid="stSidebar"] [data-testid="stBaseButton-primary"]::before {
    content: ""; position: absolute; left: 0; top: 0.5rem; bottom: 0.5rem; width: 3px;
    border-radius: 2px; background: var(--sh-latao);
  }
  [data-testid="stSidebar"] [data-testid="stCaption"] { color: #7F8BA0 !important; }

  .sh-brand { display: flex; align-items: center; gap: 0.75rem; margin: 0.25rem 0 1.5rem; }
  .sh-mark {
    flex: none; width: 44px; height: 44px; border-radius: 10px;
    display: grid; place-items: center;
    background: var(--sh-sola); color: #FBF3E6;
    font-family: var(--sh-slab); font-weight: 700; font-size: 1.1rem; letter-spacing: 0.02em;
    outline: 1.5px dashed rgba(251, 243, 230, 0.55); outline-offset: -6px;
    box-shadow: inset 0 -2px 0 rgba(0, 0, 0, 0.18);
  }
  .sh-brand-name {
    margin: 0; font-family: var(--sh-slab); font-weight: 600;
    font-size: 1.15rem; line-height: 1.15; color: #F4F6FA;
  }
  .sh-brand-sub { margin: 0.2rem 0 0; color: #8D99AE; font-size: 0.8rem; }

  .sh-side-rule { border: 0; border-top: 1px solid #1C2536; margin: 1.25rem 0 0.75rem; }
  .sh-user { font-weight: 600; font-size: 0.875rem; color: #E7EBF2; margin: 0; }
  .sh-user-mail { color: #8D99AE; font-size: 0.775rem; margin: 0.2rem 0 0.6rem; }

  /* ---------- Cabeçalho de página com costura ---------- */
  .sh-page-head { margin: 0 0 1.5rem; color: var(--sh-sola-clara); }
  .sh-page-head .sh-title {
    font-family: var(--sh-slab); font-size: 2.1rem; font-weight: 600;
    color: var(--sh-tinta); margin: 0; letter-spacing: -0.01em; line-height: 1.15;
  }
  .sh-page-head .sh-desc {
    margin: 0.4rem 0 0; color: var(--sh-gasto); font-size: 0.95rem;
    line-height: 1.5; max-width: 40rem;
  }
  .sh-page-head::after {
    content: ""; display: block; height: 2px; margin-top: 1rem;
    background: var(--sh-pesponto-h); opacity: 0.45;
  }

  .sh-section {
    display: flex; align-items: baseline; gap: 0.5rem;
    font-family: var(--sh-slab); font-weight: 600; font-size: 1.25rem;
    color: var(--sh-tinta); margin: 1.5rem 0 0.25rem;
  }
  .sh-section .sh-count {
    font-family: inherit; font-size: 0.85rem; font-weight: 600;
    color: var(--sh-sola-clara); background: rgba(227, 168, 108, 0.14); border-radius: 999px; padding: 0.05rem 0.55rem;
  }
  [data-testid="stDialog"] .sh-section { font-size: 1.1rem; margin-top: 0.75rem; }

  .sh-empty {
    border: 2px dashed #2E3B52; border-radius: 0.75rem; padding: 2rem 1.25rem;
    text-align: center; background: rgba(21, 29, 44, 0.6); color: var(--sh-gasto);
  }
  .sh-empty strong {
    display: block; color: var(--sh-tinta); font-family: var(--sh-slab);
    font-size: 1.2rem; font-weight: 600; margin-bottom: 0.25rem;
  }

  /* ---------- Controles ---------- */
  .stButton > button { min-height: 2.5rem; font-weight: 600; font-size: 0.9rem; }
  [data-testid="stBaseButton-primary"] { box-shadow: inset 0 -2px 0 rgba(0, 0, 0, 0.18); }
  [data-testid="stBaseButton-primary"]:hover { background: var(--sh-sola-escura) !important; border-color: var(--sh-sola-escura) !important; }
  [data-testid="stBaseButton-secondary"] { background: var(--sh-papel); }

  [data-testid="stHorizontalBlock"] { align-items: flex-end !important; gap: 0.75rem !important; }
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { min-width: 0 !important; }
  .stSelectbox, .stTextInput, .stNumberInput, .stDateInput { margin-bottom: 0 !important; }
  [data-testid="stWidgetLabel"] { margin-bottom: 0.25rem !important; }
  [data-testid="stWidgetLabel"] p { font-weight: 500; color: #C3CBD8; }

  .stTabs [data-baseweb="tab-list"] { gap: 1.25rem; }
  .stTabs [data-baseweb="tab"] { font-weight: 600; font-size: 0.95rem; padding-left: 0.1rem; padding-right: 0.1rem; }
  .stTabs [data-baseweb="tab-panel"] { padding-top: 1.1rem !important; }
  .stTabs [data-baseweb="tab"][aria-selected="true"] { color: var(--sh-sola-clara) !important; }

  div[data-testid="stDataFrame"] {
    border-radius: 0.6rem; overflow: hidden; background: var(--sh-papel);
    margin-top: 0.5rem; margin-bottom: 1rem;
  }

  /* ---------- Indicadores ---------- */
  .sh-metrics {
    display: grid; grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 0.75rem; margin: 0 0 1.5rem;
  }
  .sh-metric, [class*="st-key-shcard_"] {
    background: var(--sh-papel) !important;
    border: 1px solid var(--sh-costura) !important;
    border-radius: 0.75rem !important;
    min-width: 0;
  }
  .sh-metric { position: relative; padding: 0.9rem 1.1rem 1rem; }
  .sh-metric:hover, .sh-metric:focus-within { z-index: 5; }
  .sh-metric-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 0.5rem; }
  .sh-metric-label, .sh-card-label { display: block; color: var(--sh-gasto); font-size: 0.85rem; line-height: 1.3; }
  .sh-help {
    position: relative; flex: none; display: inline-flex; align-items: center; justify-content: center;
    width: 1.15rem; height: 1.15rem; margin-top: 0.05rem; border-radius: 50%;
    border: 1px solid var(--sh-costura); color: var(--sh-latao); background: transparent;
    font-size: 0.72rem; font-weight: 700; line-height: 1; cursor: help;
  }
  .sh-help:focus { outline: 2px solid var(--sh-latao); outline-offset: 2px; }
  .sh-tip {
    position: absolute; top: calc(100% + 0.4rem); right: 0; z-index: 6;
    width: max-content; max-width: 16rem; padding: 0.5rem 0.65rem; border-radius: 0.45rem;
    background: #101722; color: var(--sh-tinta); border: 1px solid var(--sh-costura);
    font-size: 0.78rem; font-weight: 500; line-height: 1.4; text-align: left; white-space: normal;
    box-shadow: 0 10px 24px rgba(0, 0, 0, 0.4);
    opacity: 0; visibility: hidden; pointer-events: none;
  }
  .sh-help:hover .sh-tip, .sh-help:focus .sh-tip { opacity: 1; visibility: visible; }
  .sh-metric strong, .sh-card-value {
    display: block; margin-top: 0.3rem; color: var(--sh-tinta);
    font-family: var(--sh-sans); font-size: 1.5rem; font-weight: 600; letter-spacing: -0.02em;
    line-height: 1.15; font-variant-numeric: tabular-nums lining-nums; white-space: nowrap;
    overflow: hidden; text-overflow: ellipsis;
  }
  .sh-card-value { font-size: 1.85rem; margin-bottom: 0.15rem; }
  .sh-metric-negative strong, .sh-card-negative .sh-card-value { color: var(--sh-negativo); }
  .sh-metric-alert strong, .sh-card-alert .sh-card-value { color: var(--sh-alerta); }
  .sh-card-alert .sh-card-label::before {
    content: ""; display: inline-block; width: 7px; height: 7px; margin-right: 0.4rem;
    border-radius: 50%; background: var(--sh-latao); vertical-align: 0.08em;
  }

  [class*="st-key-shcard_"] { padding: 1rem 1.1rem 0.6rem !important; gap: 0.35rem !important; }
  [data-testid="stDialog"] h2 { font-family: var(--sh-slab) !important; font-weight: 600 !important; }
  [class*="st-key-shcard_"] [data-testid="stBaseButton-tertiary"] {
    color: var(--sh-sola-clara) !important; font-weight: 600; padding: 0 !important;
    min-height: 2rem; justify-content: flex-start;
  }
  [class*="st-key-shcard_"] [data-testid="stBaseButton-tertiary"]:hover { color: #F2C08E !important; text-decoration: underline; }

  [data-testid="stToastContainer"] { z-index: 100001 !important; }
  [data-testid="stToast"] {
    background: var(--sh-couro-2) !important; color: var(--sh-tinta) !important;
    border: 1px solid var(--sh-costura) !important; border-left: 3px solid var(--sh-latao) !important;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45) !important;
  }

  .sh-total { margin: 0.35rem 0 0.85rem; color: var(--sh-tinta); font-size: 0.95rem; }
  .sh-total strong { font-size: 1.2rem; font-weight: 600; font-variant-numeric: tabular-nums; }
  /* formulário de cliente/fornecedor: mensagens sob o campo não empurram a linha */
  .st-key-sh_form_pessoa [data-testid="stHorizontalBlock"] { align-items: flex-start !important; }
  .st-key-sh_form_pessoa [data-testid="stButtonGroup"] button { min-height: 2.5rem; }
  .sh-campo-msg { margin: -0.6rem 0 0.6rem; font-size: 0.8rem; line-height: 1.35; color: var(--sh-gasto); }
  .sh-campo-msg.sh-erro { color: var(--sh-negativo); }
  .sh-campo-msg.sh-aviso { color: var(--sh-alerta); }

  @media (max-width: 1100px) {
    .sh-metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
  @media (max-width: 640px) {
    [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; }
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
      flex: 1 1 calc(50% - 0.75rem) !important; min-width: calc(50% - 0.75rem) !important;
    }
    .sh-page-head .sh-title { font-size: 1.7rem; }
    .sh-card-value { font-size: 1.35rem; }
    .sh-card-label { min-height: 2.6em; }
    .sh-metric strong { font-size: 1.25rem; }
  }
</style>
"""

_LOADER_HTML = """
<style>
  #sh-page-loader {
    position: fixed; inset: 0; z-index: 99999;
    display: none; align-items: center; justify-content: center;
    background: rgba(13, 19, 32, 0.94);
    backdrop-filter: blur(2px);
    flex-direction: column; gap: 0.85rem;
    font-family: 'IBM Plex Sans', ui-sans-serif, system-ui, sans-serif;
  }
  #sh-page-loader.sh-show { display: flex; }
  #sh-page-loader .sh-spin {
    width: 36px; height: 36px; border-radius: 50%;
    border: 3px dashed #2E3B52; border-top: 3px solid #E3A86C;
    animation: sh-spin 0.8s linear infinite;
  }
  #sh-page-loader .sh-load-label { color: #AEB8C9; font-size: 0.875rem; font-weight: 600; }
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


# Máscara enquanto digita (CPF, CNPJ, CEP, telefone). O campo é reconhecido pelo
# placeholder; "#" aceita dígito e "A" letra ou dígito (CNPJ alfanumérico).
# O código roda no documento pai, não no iframe, para sobreviver aos reruns.
_MASCARAS_JS = r"""
(function () {
  var MASCARAS = {
    "000.000.000-00": "###.###.###-##",
    "00.000.000/0000-00": "AA.AAA.AAA/AAAA-##",
    "00000-000": "#####-###",
    "(87) 99900-1122": "tel"
  };
  var setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set;

  function limpar(v, alnum) {
    return alnum ? v.toUpperCase().replace(/[^0-9A-Z]/g, "") : v.replace(/\D/g, "");
  }
  function formatar(valor, padrao) {
    var alnum = padrao.indexOf("A") >= 0;
    var chars = limpar(valor, alnum);
    if (padrao === "tel") {
      if (chars.length > 11 && chars.indexOf("55") === 0) chars = chars.slice(2);
      chars = chars.slice(0, 11);
      padrao = chars.length > 10 ? "(##) #####-####" : "(##) ####-####";
    }
    var out = "", i = 0;
    for (var p = 0; p < padrao.length && i < chars.length; p++) {
      var slot = padrao[p];
      if (slot === "#" || slot === "A") {
        while (i < chars.length && !(slot === "A" || /[0-9]/.test(chars[i]))) i++;
        if (i >= chars.length) break;
        out += chars[i++];
      } else {
        out += slot;
      }
    }
    return out.replace(/[^0-9A-Z]+$/, "");
  }
  function posicao(texto, n) {
    if (n <= 0) return 0;
    for (var j = 0, k = 0; j < texto.length; j++) {
      if (/[0-9A-Za-z]/.test(texto[j]) && ++k === n) return j + 1;
    }
    return texto.length;
  }
  function padraoDe(el) {
    return el && el.tagName === "INPUT" ? MASCARAS[el.getAttribute("placeholder")] : null;
  }

  document.addEventListener("input", function (e) {
    var el = e.target, padrao = padraoDe(el);
    if (!padrao) return;
    var antes = el.value;
    var alnum = padrao.indexOf("A") >= 0;
    var cursor = el.selectionStart == null ? antes.length : el.selectionStart;
    var n = limpar(antes.slice(0, cursor), alnum).length;
    var novo = formatar(antes, padrao);
    if (novo === antes) return;
    // setter nativo: o React enxerga a mudança e guarda o valor já formatado
    setter.call(el, novo);
    var pos = posicao(novo, n);
    try { el.setSelectionRange(pos, pos); } catch (_) {}
  }, true);

  document.addEventListener("focusin", function (e) {
    var padrao = padraoDe(e.target);
    if (padrao && padrao.indexOf("A") < 0) e.target.setAttribute("inputmode", "numeric");
  }, true);
})();
"""

_MASCARAS_HTML = (
    "<script>(function(){var d=window.parent.document;"
    "if(d.getElementById('sh-mascaras-v1'))return;"
    "var s=d.createElement('script');s.id='sh-mascaras-v1';"
    f"s.textContent={json.dumps(_MASCARAS_JS)};d.head.appendChild(s);}})();</script>"
)


def inject_styles() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)
    components.html(_LOADER_HTML + _MASCARAS_HTML, height=0, scrolling=False)
