from __future__ import annotations

from datetime import date

import streamlit as st

from services import cadastro, comprovante, storage, vendas
from ui import componentes as comp, constantes as const, formatacao as fmt
from ui.auth import current_email


def render() -> None:
    comp.page_header("Vendas")

    top_l, top_r = st.columns([3, 1], vertical_alignment="bottom")
    with top_l:
        filtro = st.selectbox("Status", const.STATUS_VENDA, key="vd_status_f")
    with top_r:
        if st.button("Novo orçamento", type="primary", use_container_width=True, key="btn_nova_venda"):
            st.session_state.pop("vd_tipo_anterior", None)
            _dialog_nova_venda()

    codigo = const.status_venda_codigo(filtro)
    df = vendas.listar_vendas(None if codigo == "todos" else codigo)
    if df.empty:
        comp.empty_state("Nenhuma venda", "Clique em Novo orçamento para começar uma venda.")
        return

    row = comp.select_row(df, const.COLS_VENDA, key=f"vd_table_{filtro}")
    if row is None:
        st.caption("Selecione uma venda para ver os itens, editar ou confirmar o orçamento.")
        return

    st.caption(f"{row['numero']} · {row['cliente']} · {fmt.texto(row['tipo_venda'])}")
    itens = vendas.itens_venda(str(row["id"]))
    comp.show_frame(itens, const.COLS_ITEM)
    comp.historico_documento("venda", str(row["id"]))

    status = fmt.codigo(row["status"])
    if status == "Confirmada":
        try:
            nome, conteudo = comprovante.comprovante_venda(str(row["id"]))
            st.download_button(
                "Baixar comprovante", conteudo, file_name=nome, mime="text/html",
                key="vd_comprovante", help="Abra o arquivo no navegador para imprimir ou salvar em PDF.",
            )
        except Exception as e:
            comp.erro(e)
    if status != "Rascunho":
        st.caption(f"Venda {fmt.legenda(row['status'], 'status').lower()}.")
        return

    c1, c2, c3, _ = st.columns([1, 1, 1, 1])
    if c1.button("Editar orçamento", key="vd_edit", use_container_width=True):
        st.session_state.venda_edit_itens = comp.itens_para_estado(itens)
        st.session_state.pop("vd_tipo_anterior", None)
        _dialog_editar_venda(row)
    if c2.button("Confirmar venda", type="primary", key="vd_confirm", use_container_width=True):
        try:
            result = vendas.confirmar_venda(str(row["id"]), usuario_email=current_email())
            extra = " e conta a receber gerada" if result.get("conta_receber_id") else ""
            comp.sucesso_e_recarregar(
                f"Venda {result['numero']} confirmada. Estoque baixado{extra}."
            )
        except Exception as e:
            comp.erro(e)
    if c3.button("Cancelar orçamento", key="vd_cancel", use_container_width=True):
        venda_id = str(row["id"])
        comp.dialog_cancelar(
            f"Orçamento {row['numero']} · {row['cliente']}",
            lambda motivo: vendas.cancelar_venda(venda_id, current_email(), motivo),
            "Orçamento cancelado.",
            motivo_obrigatorio=False,
        )


@st.dialog("Novo orçamento", width="large")
def _dialog_nova_venda() -> None:
    _form_venda(None)


@st.dialog("Editar orçamento", width="large")
def _dialog_editar_venda(venda) -> None:
    _form_venda(venda)


def _form_venda(venda) -> None:
    editando = venda is not None
    state_key = "venda_edit_itens" if editando else "venda_itens"
    kp = f"vde_{venda['id']}" if editando else "vd"

    clientes = cadastro.listar_clientes()
    produtos = cadastro.listar_produtos()
    if clientes.empty or produtos.empty:
        st.warning("Cadastre clientes e produtos antes de registrar vendas.")
        return

    cli_map = const.mapa_rotulos(
        [(str(r["nome"]), str(r["id"])) for _, r in clientes.iterrows()]
    )
    if editando:
        cli_map = comp.incluir_atual(
            cli_map, venda["cliente_id"], venda.get("cliente"), "O cliente"
        )
    precos = {
        "Atacado": {str(r["id"]): float(r["preco_atacado"]) for _, r in produtos.iterrows()},
        "Revenda": {str(r["id"]): float(r["preco_revenda"]) for _, r in produtos.iterrows()},
    }
    prod_estoque = {str(r["id"]): float(r["estoque_atual"]) for _, r in produtos.iterrows()}
    prod_foto = {
        str(r["id"]): storage.url_publica(fmt.texto(r.get("foto_path")) or None)
        for _, r in produtos.iterrows()
    }
    st.session_state.setdefault(state_key, [])

    if editando:
        st.caption(f"Orçamento {venda['numero']}")
    cliente = st.selectbox(
        "Cliente",
        list(cli_map.keys()),
        index=comp.indice_de(cli_map, venda["cliente_id"]) if editando else 0,
        key=f"{kp}_cli",
    )
    tipo_atual = fmt.texto(venda["tipo_venda"]) if editando else ""
    tipo_venda = st.radio(
        "Tipo de venda",
        vendas.TIPOS_VENDA,
        index=vendas.TIPOS_VENDA.index(tipo_atual) if tipo_atual in vendas.TIPOS_VENDA else 0,
        horizontal=True,
        key=f"{kp}_tipo",
        help="Define a tabela de preço sugerida para os itens.",
    )
    prod_preco = precos[tipo_venda]
    if st.session_state.get("vd_tipo_anterior") not in (None, tipo_venda):
        for item in st.session_state[state_key]:
            item["preco_unitario"] = prod_preco.get(item["produto_id"], item["preco_unitario"])
        if st.session_state[state_key]:
            comp.toast(f"Preços dos itens atualizados para a tabela de {tipo_venda.lower()}.", "info")
    st.session_state.vd_tipo_anterior = tipo_venda
    data_v = st.date_input(
        "Data da venda",
        value=comp.como_data(venda["data_venda"]) if editando else date.today(),
        format="DD/MM/YYYY",
        key=f"{kp}_data",
    )
    obs = st.text_input(
        "Observações",
        value=fmt.texto(venda.get("observacoes")) if editando else "",
        key=f"{kp}_obs",
    )

    def _avisar_estoque(pid: str, qty: float) -> None:
        if qty > prod_estoque.get(pid, 0):
            st.session_state.vd_aviso_estoque = True

    comp.section_title("Itens")
    pid = comp.seletor_itens(produtos, state_key, kp, prod_preco, ao_adicionar=_avisar_estoque)
    if prod_foto.get(pid):
        st.image(prod_foto[pid], width=120)

    itens = st.session_state[state_key]
    if st.session_state.pop("vd_aviso_estoque", False):
        comp.toast("Quantidade maior que o estoque. A confirmação da venda valida o saldo.", "aviso")
    comp.render_linhas(state_key, kp)

    col_a, col_b, col_c = st.columns(3)
    if col_a.button("Limpar itens", disabled=not itens, key=f"{kp}_clear"):
        st.session_state[state_key] = []
        st.rerun(scope="fragment")
    salvar_label = "Salvar alterações" if editando else "Salvar orçamento"
    if col_b.button(salvar_label, type="primary", disabled=not itens, key=f"{kp}_save"):
        try:
            if editando:
                result = vendas.atualizar_venda(
                    str(venda["id"]),
                    cliente_id=cli_map[cliente],
                    itens=itens,
                    tipo_venda=tipo_venda,
                    data_venda=data_v,
                    observacoes=obs,
                    usuario_email=current_email(),
                )
            else:
                result = vendas.criar_venda(
                    cliente_id=cli_map[cliente],
                    itens=itens,
                    tipo_venda=tipo_venda,
                    data_venda=data_v,
                    observacoes=obs,
                    usuario_email=current_email(),
                )
            st.session_state[state_key] = []
            comp.sucesso_e_recarregar(
                f"Orçamento {result['numero']} atualizado." if editando
                else f"Orçamento {result['numero']} salvo. Confirme a venda quando o cliente aprovar."
            )
        except Exception as e:
            comp.erro(e)
    if col_c.button("Fechar", key=f"{kp}_close"):
        st.rerun()
