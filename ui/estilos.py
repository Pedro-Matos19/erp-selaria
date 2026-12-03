from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

_CSS = """
<style>
  html, body, [class*="css"] { font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif; }

  .block-container {
    padding-top: 2rem !important;
    padding-bottom: 3rem !important;
    padding-left: 2.25rem !important;
    padding-right: 2.25rem !important;
    max-width: 1280px !important;
  }
  iframe[height="0"], iframe[height="0px"] {
    display: none !important; position: absolute !important; height: 0 !important;
  }

  h1 { font-size: 1.5rem !important; font-weight: 600 !important; letter-spacing: -0.02em; margin-bottom: 0.15rem !important; }
  [data-testid="stCaption"] { color: #737373 !important; font-size: 0.875rem !important; line-height: 1.5 !important; }
  [data-testid="stHeader"] { background: #FFFFFF; border-bottom: 1px solid #EBEBEB; }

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

  [data-testid="stHorizontalBlock"] {
    align-items: flex-end !important;
    gap: 0.75rem !important;
  }
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
    min-width: 0 !important;
  }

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
    components.html(_LOADER_HTML, height=0, scrolling=False)
