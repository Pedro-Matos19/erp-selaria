from __future__ import annotations

import html
import logging
from datetime import date
from typing import Callable

import pandas as pd
import psycopg2
import streamlit as st
import streamlit.components.v1 as components
from psycopg2 import errors as pg_errors

from services import auditoria
from ui.constantes import COLS_EVENTOS, NAV_PAGES, mapa_rotulos
from ui.formatacao import format_brl, format_date, format_qty, present, rotulo_produto

log = logging.getLogger("selaria")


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


_FILA_TOASTS = "_sh_toasts"
_ICONES_TOAST = {
    "sucesso": ":material/check_circle:",
    "erro": ":material/error:",
    "aviso": ":material/warning:",
    "info": ":material/info:",
}


def toast(msg: str, tipo: str = "sucesso") -> None:
    """Mostra um toast agora (use quando não houver st.rerun em seguida)."""
    st.toast(msg, icon=_ICONES_TOAST.get(tipo, _ICONES_TOAST["info"]))


def sucesso_e_recarregar(msg: str, tipo: str = "sucesso") -> None:
    """Enfileira o toast para o próximo ciclo e recarrega a página (fecha diálogos)."""
    st.session_state.setdefault(_FILA_TOASTS, []).append((msg, tipo))
    st.rerun()


def _causa_banco(e: BaseException) -> BaseException:
    """pandas embrulha erros do psycopg2 em DatabaseError (com o SQL na mensagem)."""
    if isinstance(e, pd.errors.DatabaseError):
        causa = e.__cause__ or e.__context__
        if isinstance(causa, psycopg2.Error):
            return causa
    return e


_MSG_BANCO: list[tuple[type, str]] = [
    (psycopg2.OperationalError,
     "Sem conexão com o banco de dados. Verifique a internet e tente de novo."),
    (pg_errors.UniqueViolation,
     "Já existe um registro com esses dados. Tente de novo."),
    (pg_errors.ForeignKeyViolation,
     "Este registro depende de outro que não existe mais. Atualize a página e tente de novo."),
    (pg_errors.CheckViolation,
     "Algum valor está fora do permitido (por exemplo, negativo)."),
    (pg_errors.NotNullViolation,
     "Falta preencher um campo obrigatório."),
    (pg_errors.InvalidTextRepresentation,
     "Registro inválido. Atualize a página e tente de novo."),
    (psycopg2.Error,
     "Erro no banco de dados. Tente de novo; se continuar, avise o suporte."),
]


def mensagem_de_erro(e) -> str:
    """Texto para o usuário. Erros de regra (ValueError) passam como estão;
    erros técnicos viram mensagem amigável e o detalhe vai para o log."""
    if isinstance(e, str):
        return e
    if isinstance(e, ValueError):
        return str(e)
    e = _causa_banco(e)
    if isinstance(e, pg_errors.UniqueViolation):
        constraint = getattr(getattr(e, "diag", None), "constraint_name", "") or ""
        log.warning("Violação de unicidade (%s): %s", constraint, e)
        if "documento" in constraint:
            return "CPF/CNPJ já cadastrado para outro registro."
        if "numero" in constraint:
            return "Outro lançamento pegou o mesmo número agora. Tente salvar de novo."
    for tipo, texto in _MSG_BANCO:
        if isinstance(e, tipo):
            log.error("Erro de banco: %s", e, exc_info=e)
            return texto
    if isinstance(e, RuntimeError):
        # Nossos RuntimeError (configuração, storage) já têm texto para o usuário.
        log.error("Erro de execução: %s", e, exc_info=e)
        return str(e)
    log.error("Erro inesperado", exc_info=e)
    return "Algo deu errado. O erro foi registrado; tente de novo."


def erro(msg) -> None:
    """Erro de ação: toast + mensagem no lugar, para não passar despercebido."""
    texto = mensagem_de_erro(msg)
    toast(texto, "erro")
    st.error(texto)


def mostrar_toasts() -> None:
    """Exibe os toasts enfileirados antes de um st.rerun(). Chamar uma vez por ciclo."""
    for msg, tipo in st.session_state.pop(_FILA_TOASTS, []):
        toast(msg, tipo)


def _plain(text: str) -> str:
    return html.escape(text).replace("@", "&#64;")


def go(page: str) -> None:
    st.session_state.pagina = page
    st.rerun()


def metric_cards(items: list[tuple]) -> None:
    """Cartões de número. O quarto item, se vier, é o texto do ponto de interrogação."""
    cards = []
    for item in items:
        label, value, tone = item[0], item[1], item[2]
        ajuda = item[3] if len(item) > 3 else ""
        cls = "sh-metric" if tone == "default" else f"sh-metric sh-metric-{tone}"
        ajuda_html = ""
        if ajuda:
            texto = html.escape(ajuda)
            ajuda_html = (
                f'<span class="sh-help" tabindex="0" role="button" '
                f'aria-label="O que significa {html.escape(label)}">?'
                f'<span class="sh-tip">{texto}</span></span>'
            )
        cards.append(
            f'<div class="{cls}"><div class="sh-metric-top">'
            f'<span class="sh-metric-label">{html.escape(label)}</span>{ajuda_html}</div>'
            f"<strong>{html.escape(value)}</strong></div>"
        )
    st.markdown(f'<div class="sh-metrics">{"".join(cards)}</div>', unsafe_allow_html=True)


def _column_config(columns: list[tuple[str, str, str]]) -> dict:
    config = {}
    for _, label, kind in columns:
        if kind == "image":
            config[label] = st.column_config.ImageColumn(label, width="small")
        elif kind == "whatsapp":
            config[label] = st.column_config.LinkColumn(
                label, display_text="Conversar", width="small",
                help="Abre a conversa no WhatsApp",
            )
    return config


def _altura_tabela(n: int) -> int:
    """Cresce com as linhas e mostra cerca de 18 sem rolagem interna."""
    return min(38 * (n + 1) + 8, 740)


def show_frame(df: pd.DataFrame, columns: list[tuple[str, str, str]]) -> None:
    if df is None or df.empty:
        return
    st.dataframe(
        present(df, columns),
        use_container_width=True,
        hide_index=True,
        column_config=_column_config(columns),
        height=_altura_tabela(len(df)),
    )


def select_row(
    df: pd.DataFrame,
    columns: list[tuple[str, str, str]],
    key: str,
    height: int | str | None = None,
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
        height=_altura_tabela(len(src)) if height is None else height,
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


def itens_para_estado(df: pd.DataFrame) -> list[dict]:
    """Converte itens gravados (compra/venda/OS) para a lista editável da sessão."""
    if df is None or df.empty:
        return []
    return [
        {
            "produto_id": str(r["produto_id"]),
            "produto": str(r["produto"]),
            "quantidade": float(r["quantidade"]),
            "preco_unitario": float(r["preco_unitario"]),
        }
        for _, r in df.iterrows()
    ]


_ROTULOS_DETALHE = {
    "valor_total": "Total",
    "valor_anterior": "Valor anterior",
    "valor_novo": "Valor novo",
    "valor": "Valor",
    "itens": "Itens",
    "pecas": "Peças",
    "tipo_venda": "Tipo",
    "tipo_servico": "Serviço",
    "vencimento": "Vencimento",
    "data": "Data",
    "dias_atraso": "Dias de atraso",
    "motivo": "Motivo",
    "categoria": "Categoria",
    "descricao": "Descrição",
}


def _valor_detalhe(chave: str, valor) -> str:
    if isinstance(valor, dict) and set(valor) == {"de", "para"}:
        return f"{_valor_detalhe(chave, valor['de'])} → {_valor_detalhe(chave, valor['para'])}"
    if chave.startswith("valor"):
        return format_brl(valor)
    if chave in ("vencimento", "data"):
        return format_date(valor)
    return str(valor)


def detalhes_txt(detalhes) -> str:
    if not isinstance(detalhes, dict) or not detalhes:
        return ""
    return " · ".join(
        f"{_ROTULOS_DETALHE.get(k, k)}: {_valor_detalhe(k, v)}" for k, v in detalhes.items()
    )


def historico_documento(entidade: str, entidade_id: str) -> None:
    """Linha do tempo do documento: cada mudança de estado, quem fez e quando."""
    with st.expander("Histórico do documento"):
        df = auditoria.listar(entidade, str(entidade_id))
        if df.empty:
            st.caption("Nenhum evento registrado para este documento.")
            return
        df = df.copy()
        df["detalhes_txt"] = df["detalhes"].map(detalhes_txt)
        show_frame(df, COLS_EVENTOS)


@st.dialog("Cancelar")
def dialog_cancelar(
    descricao: str, acao: Callable[[str], None], msg_ok: str, motivo_obrigatorio: bool = True
) -> None:
    """Pede o motivo, executa `acao(motivo)` e recarrega. O motivo vai para o histórico."""
    st.write(descricao)
    with st.form("form_cancelar"):
        rotulo = "Motivo do cancelamento" + (" *" if motivo_obrigatorio else "")
        motivo = st.text_area(rotulo, max_chars=300)
        c1, c2 = st.columns(2)
        ok = c1.form_submit_button("Confirmar cancelamento", type="primary", use_container_width=True)
        voltar = c2.form_submit_button("Voltar", use_container_width=True)
    if voltar:
        st.rerun()
    if ok:
        if motivo_obrigatorio and not motivo.strip():
            erro("Informe o motivo do cancelamento.")
            return
        try:
            acao(motivo.strip())
            sucesso_e_recarregar(msg_ok, "aviso")
        except Exception as e:
            erro(e)


def como_data(value) -> date:
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return date.today()
    return pd.to_datetime(value).date()


def indice_de(mapa: dict[str, str], ident, padrao: int = 0) -> int:
    ids = list(mapa.values())
    ident = str(ident) if ident is not None else None
    return ids.index(ident) if ident in ids else padrao


def incluir_atual(mapa: dict[str, str], ident, rotulo, entidade: str) -> dict[str, str]:
    """Mantém na lista o registro já vinculado mesmo que tenha sido inativado.

    Sem isso o selectbox cai no primeiro item e a edição troca o vínculo sem avisar.
    """
    ident = str(ident) if ident is not None else ""
    if not ident or ident in mapa.values():
        return mapa
    nome = str(rotulo or "").strip() or "atual"
    st.warning(
        f"{entidade} {nome} está inativo. Escolha outro ou reative o cadastro para salvar."
    )
    return {f"{nome} (inativo)": ident, **mapa}


def seletor_itens(
    produtos: pd.DataFrame,
    state_key: str,
    key_prefix: str,
    precos: dict[str, float],
    rotulo: str = "Produto",
    ao_adicionar: Callable[[str, float], None] | None = None,
) -> str:
    """Linha produto/qtd/preço/Adicionar. Devolve o id do produto selecionado."""
    prod_map = mapa_rotulos(
        [
            (rotulo_produto(r["nome"], r["estoque_atual"], r.get("unidade")), str(r["id"]))
            for _, r in produtos.iterrows()
        ]
    )
    prod_nome = {str(r["id"]): str(r["nome"]) for _, r in produtos.iterrows()}
    c1, c2, c3, c4 = st.columns([3, 1, 1.2, 1.2], vertical_alignment="bottom")
    prod = c1.selectbox(rotulo, list(prod_map.keys()), key=f"{key_prefix}_prod")
    pid = prod_map[prod]
    qty = c2.number_input("Qtd", min_value=0.001, value=1.0, step=1.0, key=f"{key_prefix}_qty")
    preco = c3.number_input(
        "Preço unitário",
        min_value=0.0,
        value=float(precos.get(pid, 0.0)),
        step=0.01,
        key=f"{key_prefix}_preco_{pid}_{precos.get(pid, 0.0)}",
    )
    if c4.button("Adicionar", type="primary", key=f"{key_prefix}_add", use_container_width=True):
        if ao_adicionar is not None:
            ao_adicionar(pid, qty)
        st.session_state.setdefault(state_key, []).append(
            {"produto_id": pid, "produto": prod_nome[pid], "quantidade": qty, "preco_unitario": preco}
        )
        st.rerun(scope="fragment")
    return pid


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
