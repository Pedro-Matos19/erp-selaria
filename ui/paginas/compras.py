from __future__ import annotations

from datetime import date

import streamlit as st

from services import cadastro, compras
from ui import componentes as comp, constantes as const, formatacao as fmt
from ui.auth import current_email


def render() -> None:
    comp.page_header("Compras")

    top_l, top_r = st.columns([3, 1], vertical_alignment="bottom")
    with top_l:
        filtro = st.selectbox("Status", const.STATUS_MOV, key="cp_status_f")
    with top_r:
        if st.button("Nova compra", type="primary", use_container_width=True, key="btn_nova_compra"):
            _dialog_nova_compra()

    codigo = const.status_mov_codigo(filtro)
    df = compras.listar_compras(None if codigo == "todos" else codigo)
    if df.empty:
        comp.empty_state("Nenhuma compra", "Clique em Nova compra para registrar uma aquisição.")
        return

    row = comp.select_row(df, const.COLS_COMPRA, key=f"cp_table_{filtro}")
    if row is None:
        st.caption("Selecione uma compra para ver os itens, editar ou confirmar o rascunho.")
        return

    st.caption(f"{row['numero']} · {row['fornecedor']}")
    itens = compras.itens_compra(str(row["id"]))
    comp.show_frame(itens, const.COLS_ITEM)
    comp.historico_documento("compra", str(row["id"]))

    if fmt.codigo(row["status"]) != "Rascunho":
        st.caption(f"Compra {fmt.legenda(row['status'], 'status').lower()}.")
        return

    c1, c2, c3, _ = st.columns([1, 1, 1, 1])
    if c1.button("Editar compra", key="cp_edit", use_container_width=True):
        st.session_state.compra_edit_itens = comp.itens_para_estado(itens)
        _dialog_editar_compra(row)
    if c2.button("Confirmar compra", type="primary", key="cp_confirm", use_container_width=True):
        try:
            result = compras.confirmar_compra(str(row["id"]), usuario_email=current_email())
            extra = " e conta a pagar gerada" if result.get("conta_pagar_id") else ""
            comp.sucesso_e_recarregar(
                f"Compra {result['numero']} confirmada. Estoque atualizado{extra}."
            )
        except Exception as e:
            comp.erro(e)
    if c3.button("Cancelar rascunho", key="cp_cancel", use_container_width=True):
        compra_id = str(row["id"])
        comp.dialog_cancelar(
            f"Compra {row['numero']} · {row['fornecedor']}",
            lambda motivo: compras.cancelar_compra(compra_id, current_email(), motivo),
            "Compra cancelada.",
            motivo_obrigatorio=False,
        )


@st.dialog("Nova compra", width="large")
def _dialog_nova_compra() -> None:
    _form_compra(None)


@st.dialog("Editar compra", width="large")
def _dialog_editar_compra(compra) -> None:
    _form_compra(compra)


def _form_compra(compra) -> None:
    editando = compra is not None
    state_key = "compra_edit_itens" if editando else "compra_itens"
    kp = f"cpe_{compra['id']}" if editando else "cp"

    fornecedores = cadastro.listar_fornecedores()
    produtos = cadastro.listar_produtos()
    if fornecedores.empty or produtos.empty:
        st.warning("Cadastre fornecedores e produtos antes de registrar compras.")
        return

    forn_map = const.mapa_rotulos(
        [(str(r["nome"]), str(r["id"])) for _, r in fornecedores.iterrows()]
    )
    if editando:
        forn_map = comp.incluir_atual(
            forn_map, compra["fornecedor_id"], compra.get("fornecedor"), "O fornecedor"
        )
    prod_preco = {str(r["id"]): float(r["preco_custo"]) for _, r in produtos.iterrows()}
    st.session_state.setdefault(state_key, [])

    if editando:
        st.caption(f"Compra {compra['numero']}")
    fornecedor = st.selectbox(
        "Fornecedor",
        list(forn_map.keys()),
        index=comp.indice_de(forn_map, compra["fornecedor_id"]) if editando else 0,
        key=f"{kp}_forn",
    )
    data_c = st.date_input(
        "Data da compra",
        value=comp.como_data(compra["data_compra"]) if editando else date.today(),
        format="DD/MM/YYYY",
        key=f"{kp}_data",
    )
    obs = st.text_input(
        "Observações",
        value=fmt.texto(compra.get("observacoes")) if editando else "",
        key=f"{kp}_obs",
    )

    comp.section_title("Itens")
    comp.seletor_itens(produtos, state_key, kp, prod_preco)
    itens = st.session_state[state_key]
    comp.render_linhas(state_key, kp)

    col_a, col_b, col_c = st.columns(3)
    if col_a.button("Limpar itens", disabled=not itens, key=f"{kp}_clear"):
        st.session_state[state_key] = []
        st.rerun(scope="fragment")
    salvar_label = "Salvar alterações" if editando else "Salvar rascunho"
    if col_b.button(salvar_label, type="primary", disabled=not itens, key=f"{kp}_save"):
        try:
            if editando:
                result = compras.atualizar_compra(
                    str(compra["id"]),
                    fornecedor_id=forn_map[fornecedor],
                    itens=itens,
                    data_compra=data_c,
                    observacoes=obs,
                    usuario_email=current_email(),
                )
            else:
                result = compras.criar_compra(
                    fornecedor_id=forn_map[fornecedor],
                    itens=itens,
                    data_compra=data_c,
                    observacoes=obs,
                    usuario_email=current_email(),
                )
            st.session_state[state_key] = []
            comp.sucesso_e_recarregar(
                f"Compra {result['numero']} atualizada." if editando
                else f"Compra {result['numero']} salva como rascunho."
            )
        except Exception as e:
            comp.erro(e)
    if col_c.button("Fechar", key=f"{kp}_close"):
        st.rerun()
