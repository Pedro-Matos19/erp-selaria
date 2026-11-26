"""UI — módulo Operacional (ordens de serviço)."""

from __future__ import annotations

import streamlit as st

from modules.auth_utils import current_email
from services import cadastro, operacional


def render() -> None:
    st.header("Operacional")
    st.caption("Ordens de serviço: ajuste, conserto e reforma de selas/arreios")

    tab_nova, tab_lista = st.tabs(["Nova OS", "Listagem / ações"])

    with tab_nova:
        _nova()
    with tab_lista:
        _lista()


def _nova() -> None:
    clientes = cadastro.listar_clientes()
    produtos = cadastro.listar_produtos()
    if clientes.empty:
        st.warning("Cadastre clientes antes de abrir OS.")
        return

    cli_map = {r["nome"]: str(r["id"]) for _, r in clientes.iterrows()}
    cliente = st.selectbox("Cliente", list(cli_map.keys()), key="os_cli")
    tipo = st.selectbox("Tipo de serviço", operacional.TIPOS_SERVICO)
    descricao = st.text_area("Descrição do serviço *")
    mao_obra = st.number_input("Valor mão de obra (R$)", min_value=0.0, step=10.0)
    obs = st.text_input("Observações", key="os_obs")

    if "os_pecas" not in st.session_state:
        st.session_state.os_pecas = []

    st.subheader("Peças consumidas (opcional)")
    if not produtos.empty:
        prod_map = {
            f"{r['nome']} (estoque: {r['estoque_atual']})": str(r["id"])
            for _, r in produtos.iterrows()
        }
        prod_preco = {str(r["id"]): float(r["preco_venda"]) for _, r in produtos.iterrows()}
        c1, c2, c3, c4 = st.columns([3, 1, 1, 1])
        prod = c1.selectbox("Peça/produto", list(prod_map.keys()), key="os_prod")
        pid = prod_map[prod]
        qty = c2.number_input("Qtd", min_value=0.001, value=1.0, key="os_qty")
        preco = c3.number_input(
            "Preço", min_value=0.0, value=prod_preco.get(pid, 0.0), step=0.01, key="os_preco"
        )
        if c4.button("Add peça"):
            st.session_state.os_pecas.append(
                {
                    "produto_id": pid,
                    "produto": prod,
                    "quantidade": qty,
                    "preco_unitario": preco,
                }
            )

    if st.session_state.os_pecas:
        st.dataframe(st.session_state.os_pecas, use_container_width=True, hide_index=True)
        if st.button("Limpar peças"):
            st.session_state.os_pecas = []
            st.rerun()

    if st.button("Abrir ordem de serviço", type="primary"):
        if not descricao.strip():
            st.error("Descrição obrigatória")
        else:
            try:
                result = operacional.criar_ordem(
                    cliente_id=cli_map[cliente],
                    descricao=descricao,
                    tipo_servico=tipo,
                    valor_mao_obra=mao_obra,
                    pecas=st.session_state.os_pecas,
                    observacoes=obs,
                    usuario_email=current_email(),
                )
                st.session_state.os_pecas = []
                st.success(f"OS {result['numero']} aberta — total R$ {result['valor_total']:.2f}")
                st.rerun()
            except Exception as e:
                st.error(str(e))


def _lista() -> None:
    df = operacional.listar_ordens()
    st.dataframe(df, use_container_width=True, hide_index=True)

    abertas = (
        df[df["status"].isin(["aberta", "em_andamento"])] if not df.empty else df
    )
    if abertas.empty:
        st.caption("Nenhuma OS aberta ou em andamento.")
        return

    opcoes = {
        f"{r['numero']} — {r['cliente']} — {r['status']} — R$ {r['valor_total']:.2f}": str(r["id"])
        for _, r in abertas.iterrows()
    }
    escolha = st.selectbox("Selecionar OS", list(opcoes.keys()), key="os_sel")
    oid = opcoes[escolha]
    st.dataframe(operacional.itens_ordem(oid), use_container_width=True, hide_index=True)

    row = abertas[abertas["id"].astype(str) == oid].iloc[0]
    c1, c2, c3 = st.columns(3)
    if row["status"] == "aberta" and c1.button("Iniciar OS"):
        try:
            operacional.iniciar_ordem(oid)
            st.success("OS em andamento")
            st.rerun()
        except Exception as e:
            st.error(str(e))
    if c2.button("Finalizar OS", type="primary"):
        try:
            result = operacional.finalizar_ordem(oid, usuario_email=current_email())
            st.success(
                f"{result['numero']} finalizada: peças consumidas e conta a receber gerada."
            )
            st.rerun()
        except Exception as e:
            st.error(str(e))
    if c3.button("Cancelar OS"):
        try:
            operacional.cancelar_ordem(oid)
            st.warning("OS cancelada")
            st.rerun()
        except Exception as e:
            st.error(str(e))
