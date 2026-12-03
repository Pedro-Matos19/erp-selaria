from __future__ import annotations

import streamlit as st

from services import cadastro, operacional
from ui import componentes as comp, constantes as const, formatacao as fmt
from ui.auth import current_email


def render() -> None:
    comp.page_header("Operacional")

    top_l, top_r = st.columns([3, 1], vertical_alignment="bottom")
    with top_l:
        filtro = st.selectbox("Status", const.STATUS_OS, key="os_status_f")
    with top_r:
        if st.button("Nova OS", type="primary", use_container_width=True, key="btn_nova_os"):
            _dialog_nova_os()

    codigo = const.status_os_codigo(filtro)
    df = operacional.listar_ordens(None if codigo == "todos" else codigo)
    if df.empty:
        comp.empty_state("Nenhuma ordem de serviço", "Clique em Nova OS para abrir uma ordem.")
        return

    row = comp.select_row(df, const.COLS_OS, key=f"os_table_{filtro}")
    if row is None:
        st.caption("Selecione uma ordem para ver as peças e atualizar o status.")
        return

    status = fmt.codigo(row["status"])
    st.caption(f"{row['numero']} · {row['cliente']} · {fmt.legenda(status, 'status')}")
    if row.get("descricao"):
        st.write(row["descricao"])
    comp.show_frame(operacional.itens_ordem(str(row["id"])), const.COLS_ITEM)

    if status not in {"Aberta", "Em_andamento"}:
        st.caption("Esta ordem não tem ações pendentes.")
        return

    c1, c2, c3 = st.columns(3)
    if status == "Aberta" and c1.button("Iniciar OS", key="os_start"):
        try:
            operacional.iniciar_ordem(str(row["id"]))
            st.success("OS em andamento.")
            st.rerun()
        except Exception as e:
            st.error(str(e))
    if c2.button("Finalizar OS", type="primary", key="os_finish"):
        try:
            result = operacional.finalizar_ordem(str(row["id"]), usuario_email=current_email())
            st.success(f"OS {result['numero']} finalizada. Peças consumidas e conta a receber gerada.")
            st.rerun()
        except Exception as e:
            st.error(str(e))
    if c3.button("Cancelar OS", key="os_cancel"):
        try:
            operacional.cancelar_ordem(str(row["id"]))
            st.warning("OS cancelada.")
            st.rerun()
        except Exception as e:
            st.error(str(e))


@st.dialog("Nova ordem de serviço", width="large")
def _dialog_nova_os() -> None:
    clientes = cadastro.listar_clientes()
    produtos = cadastro.listar_produtos()
    if clientes.empty:
        st.warning("Cadastre clientes antes de abrir uma OS.")
        return

    cli_map = const.mapa_rotulos(
        [(str(r["nome"]), str(r["id"])) for _, r in clientes.iterrows()]
    )
    tipos = const.labels_de(operacional.TIPOS_SERVICO, const.TIPO_SERVICO_LABEL)
    cliente = st.selectbox("Cliente", list(cli_map.keys()), key="os_cli")
    tipo = st.selectbox("Tipo de serviço", tipos)
    descricao = st.text_area("Descrição do serviço *")
    mao_obra = st.number_input("Mão de obra", min_value=0.0, step=10.0)
    obs = st.text_input("Observações", key="os_obs")

    if "os_pecas" not in st.session_state:
        st.session_state.os_pecas = []

    comp.section_title("Peças")
    if produtos.empty:
        st.caption("Nenhum produto ativo para lançar como peça.")
    else:
        prod_map = const.mapa_rotulos(
            [
                (
                    fmt.rotulo_produto(r["nome"], r["estoque_atual"], r.get("unidade")),
                    str(r["id"]),
                )
                for _, r in produtos.iterrows()
            ]
        )
        prod_nome = {str(r["id"]): str(r["nome"]) for _, r in produtos.iterrows()}
        prod_preco = {str(r["id"]): float(r["preco_revenda"]) for _, r in produtos.iterrows()}
        c1, c2, c3, c4 = st.columns([3, 1, 1.2, 1.2], vertical_alignment="bottom")
        prod = c1.selectbox("Peça", list(prod_map.keys()), key="os_prod")
        pid = prod_map[prod]
        qty = c2.number_input("Qtd", min_value=0.001, value=1.0, key="os_qty")
        preco = c3.number_input(
            "Preço unitário",
            min_value=0.0,
            value=prod_preco.get(pid, 0.0),
            step=0.01,
            key=f"os_preco_{pid}",
        )
        if c4.button("Adicionar", type="primary", key="os_add", use_container_width=True):
            st.session_state.os_pecas.append(
                {
                    "produto_id": pid,
                    "produto": prod_nome[pid],
                    "quantidade": qty,
                    "preco_unitario": preco,
                }
            )
            st.rerun(scope="fragment")

    total_pecas = comp.render_linhas("os_pecas", "os", rotulo_total="Peças")
    total_os = total_pecas + float(mao_obra)
    st.markdown(
        f'<p class="sh-total">Total da OS <strong>{fmt.format_brl(total_os)}</strong></p>',
        unsafe_allow_html=True,
    )

    col_a, col_b = st.columns(2)
    if col_a.button("Abrir OS", type="primary"):
        if not descricao.strip():
            st.error("Informe a descrição do serviço.")
        else:
            try:
                result = operacional.criar_ordem(
                    cliente_id=cli_map[cliente],
                    descricao=descricao,
                    tipo_servico=const.codigo_de(tipo, const.TIPO_SERVICO_LABEL),
                    valor_mao_obra=mao_obra,
                    pecas=st.session_state.os_pecas,
                    observacoes=obs,
                    usuario_email=current_email(),
                )
                st.session_state.os_pecas = []
                st.success(
                    f"OS {result['numero']} aberta. Total {fmt.format_brl(result['valor_total'])}."
                )
                st.rerun()
            except Exception as e:
                st.error(str(e))
    if col_b.button("Fechar", key="os_close"):
        st.rerun()
