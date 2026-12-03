from __future__ import annotations

from datetime import date

import streamlit as st

from services import cadastro, storage, vendas
from ui import componentes as comp, constantes as const, formatacao as fmt
from ui.auth import current_email


def render() -> None:
    comp.page_header("Vendas")

    top_l, top_r = st.columns([3, 1], vertical_alignment="bottom")
    with top_l:
        filtro = st.selectbox("Status", const.STATUS_MOV, key="vd_status_f")
    with top_r:
        if st.button("Nova venda", type="primary", use_container_width=True, key="btn_nova_venda"):
            _dialog_nova_venda()

    codigo = const.status_mov_codigo(filtro)
    df = vendas.listar_vendas(None if codigo == "todos" else codigo)
    if df.empty:
        comp.empty_state("Nenhuma venda", "Clique em Nova venda para registrar.")
        return

    row = comp.select_row(df, const.COLS_VENDA, key=f"vd_table_{filtro}")
    if row is None:
        st.caption("Selecione uma venda para ver os itens e confirmar o rascunho.")
        return

    st.caption(f"{row['numero']} · {row['cliente']} · {fmt.texto(row['tipo_venda'])}")
    comp.show_frame(vendas.itens_venda(str(row["id"])), const.COLS_ITEM)

    if fmt.codigo(row["status"]) != "Rascunho":
        st.caption(f"Venda {fmt.legenda(row['status'], 'status').lower()}.")
        return

    c1, c2, _ = st.columns([1, 1, 2])
    if c1.button("Confirmar venda", type="primary", key="vd_confirm"):
        try:
            result = vendas.confirmar_venda(str(row["id"]), usuario_email=current_email())
            st.success(f"Venda {result['numero']} confirmada. Estoque baixado e conta a receber gerada.")
            st.rerun()
        except Exception as e:
            st.error(str(e))
    if c2.button("Cancelar rascunho", key="vd_cancel"):
        try:
            vendas.cancelar_venda(str(row["id"]))
            st.warning("Venda cancelada.")
            st.rerun()
        except Exception as e:
            st.error(str(e))


@st.dialog("Nova venda", width="large")
def _dialog_nova_venda() -> None:
    clientes = cadastro.listar_clientes()
    produtos = cadastro.listar_produtos()
    if clientes.empty or produtos.empty:
        st.warning("Cadastre clientes e produtos antes de registrar vendas.")
        return

    cli_map = const.mapa_rotulos(
        [(str(r["nome"]), str(r["id"])) for _, r in clientes.iterrows()]
    )
    prod_map = const.mapa_rotulos(
        [
            (fmt.rotulo_produto(r["nome"], r["estoque_atual"], r.get("unidade")), str(r["id"]))
            for _, r in produtos.iterrows()
        ]
    )
    prod_nome = {str(r["id"]): str(r["nome"]) for _, r in produtos.iterrows()}
    precos = {
        "Atacado": {str(r["id"]): float(r["preco_atacado"]) for _, r in produtos.iterrows()},
        "Revenda": {str(r["id"]): float(r["preco_revenda"]) for _, r in produtos.iterrows()},
    }
    prod_estoque = {str(r["id"]): float(r["estoque_atual"]) for _, r in produtos.iterrows()}
    prod_foto = {
        str(r["id"]): storage.url_publica(fmt.texto(r.get("foto_path")) or None)
        for _, r in produtos.iterrows()
    }

    if "venda_itens" not in st.session_state:
        st.session_state.venda_itens = []

    cliente = st.selectbox("Cliente", list(cli_map.keys()))
    tipo_venda = st.radio(
        "Tipo de venda", vendas.TIPOS_VENDA, horizontal=True, key="vd_tipo",
        help="Define a tabela de preço sugerida para os itens.",
    )
    prod_preco = precos[tipo_venda]
    if st.session_state.get("vd_tipo_anterior") not in (None, tipo_venda):
        for item in st.session_state.venda_itens:
            item["preco_unitario"] = prod_preco.get(item["produto_id"], item["preco_unitario"])
        if st.session_state.venda_itens:
            st.info(f"Preços dos itens atualizados para a tabela de {tipo_venda.lower()}.")
    st.session_state.vd_tipo_anterior = tipo_venda
    data_v = st.date_input("Data da venda", value=date.today(), format="DD/MM/YYYY")
    obs = st.text_input("Observações", key="vd_obs")

    comp.section_title("Itens")
    c1, c2, c3, c4 = st.columns([3, 1, 1.2, 1.2], vertical_alignment="bottom")
    prod = c1.selectbox("Produto", list(prod_map.keys()), key="vd_prod")
    pid = prod_map[prod]
    qty = c2.number_input("Qtd", min_value=0.001, value=1.0, step=1.0, key="vd_qty")
    preco = c3.number_input(
        "Preço unitário",
        min_value=0.0,
        value=prod_preco.get(pid, 0.0),
        step=0.01,
        key=f"vd_preco_{tipo_venda}_{pid}",
    )
    if c4.button("Adicionar", type="primary", key="vd_add", use_container_width=True):
        if qty > prod_estoque.get(pid, 0):
            st.session_state.vd_aviso_estoque = True
        st.session_state.venda_itens.append(
            {
                "produto_id": pid,
                "produto": prod_nome[pid],
                "quantidade": qty,
                "preco_unitario": preco,
            }
        )
        st.rerun(scope="fragment")

    if prod_foto.get(pid):
        st.image(prod_foto[pid], width=120)

    itens = st.session_state.venda_itens
    if st.session_state.pop("vd_aviso_estoque", False):
        st.warning("Quantidade maior que o estoque. A confirmação da venda valida o saldo.")
    comp.render_linhas("venda_itens", "vd")

    col_a, col_b, col_c = st.columns(3)
    if col_a.button("Limpar itens", disabled=not itens, key="vd_clear"):
        st.session_state.venda_itens = []
        st.rerun(scope="fragment")
    if col_b.button("Salvar rascunho", type="primary", disabled=not itens, key="vd_save"):
        try:
            result = vendas.criar_venda(
                cliente_id=cli_map[cliente],
                itens=st.session_state.venda_itens,
                tipo_venda=tipo_venda,
                data_venda=data_v,
                observacoes=obs,
                usuario_email=current_email(),
            )
            st.session_state.venda_itens = []
            st.success(f"Venda {result['numero']} salva como rascunho.")
            st.rerun()
        except Exception as e:
            st.error(str(e))
    if col_c.button("Fechar", key="vd_close"):
        st.rerun()
