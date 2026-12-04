"""Formulário de produto compartilhado entre Cadastro e Estoque."""
from __future__ import annotations

import streamlit as st

from services import cadastro, storage
from ui import componentes as comp, constantes as const, formatacao as fmt
from ui.auth import current_email

TIPOS_FOTO = ["jpg", "jpeg", "png", "webp"]


def categorias_labels() -> list[str]:
    return const.labels_de(cadastro.CATEGORIAS, const.CATEGORIA_LABEL)


def botoes_form(ok_label: str = "Salvar") -> tuple[bool, bool]:
    col_ok, col_cancel = st.columns(2)
    submitted = col_ok.form_submit_button(ok_label, type="primary", use_container_width=True)
    cancelled = col_cancel.form_submit_button("Cancelar", use_container_width=True)
    return submitted, cancelled


def campo_foto(key: str):
    if not storage.upload_habilitado():
        st.caption("Envio de fotos indisponível: configure SUPABASE_URL e SUPABASE_SERVICE_KEY.")
        return None
    return st.file_uploader("Foto do produto", type=TIPOS_FOTO, key=key)


def salvar_foto(produto_id: str, arquivo, caminho_anterior: str | None = None) -> str | None:
    if arquivo is None:
        return None
    caminho = storage.salvar_foto_produto(produto_id, arquivo.getvalue(), caminho_anterior)
    cadastro.atualizar_produto(produto_id, foto_path=caminho)
    return caminho


@st.dialog("Editar produto", width="large")
def dialog_editar_produto(pid: str) -> None:
    row = cadastro.obter_produto(pid)
    if row is None:
        comp.erro("Produto não encontrado.")
        return

    labels = categorias_labels()
    atual = const.CATEGORIA_LABEL.get(str(row["categoria"]), labels[0])
    foto_atual = fmt.texto(row.get("foto_path")) or None
    saldo_atual = float(row["estoque_atual"])

    with st.form(f"edit_prod_{pid}"):
        c1, c2, c3 = st.columns(3)
        n = c1.text_input("Nome *", value=fmt.texto(row["nome"]))
        cat = c2.selectbox(
            "Categoria", labels, index=labels.index(atual) if atual in labels else 0
        )
        uni = c3.text_input("Unidade", value=fmt.texto(row.get("unidade")) or "UN")
        c1, c2 = st.columns([2, 1])
        desc = c1.text_input("Descrição", value=fmt.texto(row.get("descricao")))
        loc = c2.text_input(
            "Localização", value=fmt.texto(row.get("localizacao")), placeholder="Ex.: A-03",
            help="Prateleira, corredor ou depósito.",
        )

        c1, c2, c3 = st.columns(3)
        pc = c1.number_input(
            "Preço de custo", min_value=0.0, value=float(row["preco_custo"]), step=0.01
        )
        pa = c2.number_input(
            "Preço atacado", min_value=0.0, value=float(row["preco_atacado"]), step=0.01
        )
        pr = c3.number_input(
            "Preço revenda", min_value=0.0, value=float(row["preco_revenda"]), step=0.01
        )

        c1, c2, c3 = st.columns([1, 1, 2])
        saldo = c1.number_input("Estoque atual", min_value=0.0, value=saldo_atual, step=1.0)
        em = c2.number_input(
            "Estoque mínimo", min_value=0.0, value=float(row["estoque_minimo"]), step=1.0
        )
        motivo = c3.text_input(
            "Motivo do ajuste de estoque",
            help="Obrigatório só quando o estoque atual for alterado. Fica no histórico.",
        )

        c_img, c_up = st.columns([1, 3])
        url_atual = storage.url_publica(foto_atual)
        if url_atual:
            c_img.image(url_atual, use_container_width=True)
        else:
            c_img.caption("Sem foto")
        with c_up:
            foto = campo_foto(f"edit_prod_foto_{pid}")
            remover_foto = bool(foto_atual) and st.checkbox("Remover foto atual")

        ativo = st.checkbox("Ativo", value=bool(row["ativo"]))
        submitted, cancelled = botoes_form()

    if cancelled:
        st.rerun()
    if not submitted:
        return

    mudou_saldo = abs(saldo - saldo_atual) > 1e-9
    if not n.strip():
        comp.erro("Informe o nome.")
        return
    if mudou_saldo and not motivo.strip():
        comp.erro("Informe o motivo do ajuste de estoque.")
        return

    try:
        # Campos e ajuste de estoque vão na mesma transação: ou grava tudo, ou nada.
        cadastro.atualizar_produto(
            pid,
            novo_saldo=saldo if mudou_saldo else None,
            motivo=motivo.strip(),
            usuario_email=current_email(),
            nome=n.strip(),
            categoria=const.codigo_de(cat, const.CATEGORIA_LABEL),
            descricao=desc.strip() or None,
            unidade=uni.strip() or "UN",
            localizacao=loc,
            preco_custo=pc,
            preco_atacado=pa,
            preco_revenda=pr,
            estoque_minimo=em,
            ativo=ativo,
        )
    except Exception as e:
        comp.erro(e)
        return

    try:
        if foto is not None:
            salvar_foto(pid, foto, foto_atual)
        elif remover_foto:
            storage.remover(foto_atual)
            cadastro.atualizar_produto(pid, foto_path=None)
    except Exception as e:
        comp.sucesso_e_recarregar(f"Produto atualizado, mas a foto não foi alterada: {e}", "aviso")
    msg = "Produto atualizado."
    if mudou_saldo:
        msg = f"Produto atualizado. Estoque ajustado para {fmt.format_qty(saldo)}."
    comp.sucesso_e_recarregar(msg)
