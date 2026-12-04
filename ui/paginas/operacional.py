from __future__ import annotations

import streamlit as st

from services import cadastro, comprovante, operacional
from ui import componentes as comp, constantes as const, formatacao as fmt
from ui.auth import current_email


def render() -> None:
    comp.page_header(
        "Ordens de serviço",
        "Ajuste, conserto e reforma de arreios e equipamentos na oficina.",
    )

    top_l, top_r = st.columns([3, 1], vertical_alignment="bottom")
    with top_l:
        filtro = st.selectbox("Status", const.STATUS_OS, key="os_status_f")
    with top_r:
        if st.button("Nova ordem", type="primary", use_container_width=True, key="btn_nova_os"):
            _dialog_nova_os()

    codigo = const.status_os_codigo(filtro)
    df = operacional.listar_ordens(None if codigo == "todos" else codigo)
    if df.empty:
        comp.empty_state("Nenhuma ordem de serviço", "Clique em Nova ordem para abrir uma.")
        return

    row = comp.select_row(df, const.COLS_OS, key=f"os_table_{filtro}")
    if row is None:
        return

    status = fmt.codigo(row["status"])
    st.caption(f"{row['numero']} · {row['cliente']} · {fmt.legenda(status, 'status')}")
    if row.get("descricao"):
        st.write(row["descricao"])
    pecas = operacional.itens_ordem(str(row["id"]))
    comp.show_frame(pecas, const.COLS_ITEM)
    comp.historico_documento("ordem_servico", str(row["id"]))

    if status == "Finalizada":
        try:
            nome, conteudo = comprovante.comprovante_ordem(str(row["id"]))
            st.download_button(
                "Baixar comprovante", conteudo, file_name=nome, mime="text/html",
                key="os_comprovante", help="Abra o arquivo no navegador para imprimir ou salvar em PDF.",
            )
        except Exception as e:
            comp.erro(e)
    if status not in {"Aberta", "Em_andamento"}:
        st.caption("Esta ordem não tem ações pendentes.")
        return

    c1, c2, c3, c4 = st.columns(4)
    if c1.button("Editar", key="os_edit", use_container_width=True):
        st.session_state.os_edit_pecas = comp.itens_para_estado(pecas)
        _dialog_editar_os(row)
    if status == "Aberta" and c2.button("Iniciar", key="os_start", use_container_width=True):
        try:
            operacional.iniciar_ordem(str(row["id"]), usuario_email=current_email())
            comp.sucesso_e_recarregar(f"Ordem {row['numero']} em andamento.")
        except Exception as e:
            comp.erro(e)
    if c3.button("Finalizar", type="primary", key="os_finish", use_container_width=True):
        try:
            result = operacional.finalizar_ordem(str(row["id"]), usuario_email=current_email())
            extra = " e conta a receber gerada" if result.get("conta_receber_id") else ""
            comp.sucesso_e_recarregar(
                f"Ordem {result['numero']} finalizada. Peças consumidas{extra}."
            )
        except Exception as e:
            comp.erro(e)
    if c4.button("Cancelar", key="os_cancel", use_container_width=True):
        ordem_id = str(row["id"])
        comp.dialog_cancelar(
            f"Ordem {row['numero']} · {row['cliente']}",
            lambda motivo: operacional.cancelar_ordem(ordem_id, current_email(), motivo),
            f"Ordem {row['numero']} cancelada.",
        )


@st.dialog("Nova ordem de serviço", width="large")
def _dialog_nova_os() -> None:
    _form_os(None)


@st.dialog("Editar ordem de serviço", width="large")
def _dialog_editar_os(ordem) -> None:
    _form_os(ordem)


def _form_os(ordem) -> None:
    editando = ordem is not None
    state_key = "os_edit_pecas" if editando else "os_pecas"
    kp = f"ose_{ordem['id']}" if editando else "os"

    clientes = cadastro.listar_clientes()
    produtos = cadastro.listar_produtos()
    if clientes.empty:
        st.warning("Cadastre clientes antes de abrir uma ordem de serviço.")
        return

    cli_map = const.mapa_rotulos(
        [(str(r["nome"]), str(r["id"])) for _, r in clientes.iterrows()]
    )
    if editando:
        cli_map = comp.incluir_atual(
            cli_map, ordem["cliente_id"], ordem.get("cliente"), "O cliente"
        )
    tipos = const.labels_de(operacional.TIPOS_SERVICO, const.TIPO_SERVICO_LABEL)
    tipo_atual = (
        const.TIPO_SERVICO_LABEL.get(fmt.texto(ordem["tipo_servico"]), "") if editando else ""
    )

    if editando:
        st.caption(f"Ordem {ordem['numero']}")
    cliente = st.selectbox(
        "Cliente",
        list(cli_map.keys()),
        index=comp.indice_de(cli_map, ordem["cliente_id"]) if editando else 0,
        key=f"{kp}_cli",
    )
    tipo = st.selectbox(
        "Tipo de serviço",
        tipos,
        index=tipos.index(tipo_atual) if tipo_atual in tipos else 0,
        key=f"{kp}_tipo",
    )
    descricao = st.text_area(
        "Descrição do serviço *",
        value=fmt.texto(ordem.get("descricao")) if editando else "",
        key=f"{kp}_desc",
    )
    mao_obra = st.number_input(
        "Mão de obra",
        min_value=0.0,
        value=float(ordem["valor_mao_obra"]) if editando else 0.0,
        step=10.0,
        key=f"{kp}_mao",
    )
    obs = st.text_input(
        "Observações",
        value=fmt.texto(ordem.get("observacoes")) if editando else "",
        key=f"{kp}_obs",
    )

    st.session_state.setdefault(state_key, [])

    comp.section_title("Peças")
    if produtos.empty:
        st.caption("Nenhum produto ativo para lançar como peça.")
    else:
        prod_preco = {str(r["id"]): float(r["preco_revenda"]) for _, r in produtos.iterrows()}
        comp.seletor_itens(produtos, state_key, kp, prod_preco, rotulo="Peça")

    total_pecas = comp.render_linhas(state_key, kp, rotulo_total="Peças")
    total_os = total_pecas + float(mao_obra)
    st.markdown(
        f'<p class="sh-total">Total da ordem <strong>{fmt.format_brl(total_os)}</strong></p>',
        unsafe_allow_html=True,
    )

    col_a, col_b = st.columns(2)
    if col_a.button("Salvar alterações" if editando else "Abrir ordem", type="primary", key=f"{kp}_save"):
        if not descricao.strip():
            comp.erro("Informe a descrição do serviço.")
        else:
            try:
                dados = dict(
                    cliente_id=cli_map[cliente],
                    descricao=descricao,
                    tipo_servico=const.codigo_de(tipo, const.TIPO_SERVICO_LABEL),
                    valor_mao_obra=mao_obra,
                    pecas=st.session_state[state_key],
                    observacoes=obs,
                )
                if editando:
                    result = operacional.atualizar_ordem(
                        str(ordem["id"]), **dados, usuario_email=current_email()
                    )
                    msg = f"Ordem {result['numero']} atualizada."
                else:
                    result = operacional.criar_ordem(**dados, usuario_email=current_email())
                    msg = (
                        f"Ordem {result['numero']} aberta. "
                        f"Total {fmt.format_brl(result['valor_total'])}."
                    )
                st.session_state[state_key] = []
                comp.sucesso_e_recarregar(msg)
            except Exception as e:
                comp.erro(e)
    if col_b.button("Fechar", key=f"{kp}_close"):
        st.rerun()
