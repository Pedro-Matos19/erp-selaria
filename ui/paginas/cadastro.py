from __future__ import annotations

import streamlit as st

from services import cadastro, storage
from ui import componentes as comp, constantes as const, formatacao as fmt


def render() -> None:
    comp.page_header("Cadastro")

    tab_cli, tab_forn, tab_prod = st.tabs(["Clientes", "Fornecedores", "Produtos"])

    with tab_cli:
        _clientes()
    with tab_forn:
        _fornecedores()
    with tab_prod:
        _produtos()


def _botoes_form(ok_label: str = "Salvar") -> tuple[bool, bool]:
    col_ok, col_cancel = st.columns(2)
    submitted = col_ok.form_submit_button(ok_label, type="primary", use_container_width=True)
    cancelled = col_cancel.form_submit_button("Cancelar", use_container_width=True)
    return submitted, cancelled


def _campos_endereco(row=None) -> dict[str, str]:
    def atual(campo: str) -> str:
        return fmt.texto(row.get(campo)) if row is not None else ""

    comp.section_title("Endereço")
    c1, c2, c3 = st.columns([1.2, 3, 1])
    cep = c1.text_input("CEP", value=atual("cep"))
    logradouro = c2.text_input("Logradouro (rua, avenida...)", value=atual("logradouro"))
    numero = c3.text_input("Número", value=atual("numero"))
    c1, c2 = st.columns(2)
    complemento = c1.text_input("Complemento", value=atual("complemento"))
    bairro = c2.text_input("Bairro", value=atual("bairro"))
    c1, c2 = st.columns([3, 1])
    cidade = c1.text_input("Cidade", value=atual("cidade"))
    ufs = ("",) + const.UFS
    uf_atual = atual("estado").upper()
    estado = c2.selectbox(
        "Estado (UF)", ufs, index=ufs.index(uf_atual) if uf_atual in ufs else 0
    )
    return {
        "cep": cep,
        "logradouro": logradouro,
        "numero": numero,
        "complemento": complemento,
        "bairro": bairro,
        "cidade": cidade,
        "estado": estado,
    }


def _filtrar_situacao(df, situacao: str):
    if situacao == "Inativos" and not df.empty:
        return df[df["ativo"].eq(False)]
    return df


@st.dialog("Cadastrar cliente", width="large")
def _dialog_novo_cliente() -> None:
    with st.form("novo_cliente"):
        c1, c2 = st.columns(2)
        nome = c1.text_input("Nome *")
        documento = c2.text_input("CPF/CNPJ")
        telefone = c1.text_input("Telefone")
        email = c2.text_input("E-mail")
        endereco = _campos_endereco()
        submitted, cancelled = _botoes_form()
        if cancelled:
            st.rerun()
        if submitted:
            if not nome.strip():
                st.error("Informe o nome.")
            else:
                try:
                    cadastro.criar_cliente(
                        nome, documento=documento, telefone=telefone, email=email, **endereco
                    )
                    st.success("Cliente cadastrado.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))


@st.dialog("Editar cliente", width="large")
def _dialog_editar_cliente(cid: str, row) -> None:
    with st.form("edit_cliente"):
        c1, c2 = st.columns(2)
        n = c1.text_input("Nome *", value=fmt.texto(row["nome"]))
        d = c2.text_input("CPF/CNPJ", value=fmt.texto(row.get("documento")))
        t = c1.text_input("Telefone", value=fmt.texto(row.get("telefone")))
        e = c2.text_input("E-mail", value=fmt.texto(row.get("email")))
        en = _campos_endereco(row)
        ativo = st.checkbox("Ativo", value=bool(row["ativo"]))
        submitted, cancelled = _botoes_form()
        if cancelled:
            st.rerun()
        if submitted:
            if not n.strip():
                st.error("Informe o nome.")
            else:
                cadastro.atualizar_cliente(
                    cid, nome=n, documento=d, telefone=t, email=e, ativo=ativo, **en
                )
                st.success("Cliente atualizado.")
                st.rerun()


def _clientes() -> None:
    top_l, top_r = st.columns([3, 1], vertical_alignment="bottom")
    with top_l:
        situacao = st.selectbox("Situação", const.SITUACAO, key="cli_f")
    with top_r:
        if st.button("Cadastrar cliente", type="primary", use_container_width=True, key="btn_novo_cli"):
            _dialog_novo_cliente()

    df = cadastro.listar_clientes(apenas_ativos=(situacao == "Ativos"))
    df = _filtrar_situacao(df, situacao)

    if df.empty:
        comp.empty_state("Nenhum cliente", "Clique em Cadastrar cliente para começar.")
        return

    row = comp.select_row(df, const.COLS_PESSOA, key=f"cli_table_{situacao}")
    if row is None:
        st.caption("Selecione uma linha para editar.")
        return
    if st.button("Editar cliente", type="primary", key="btn_edit_cli"):
        _dialog_editar_cliente(str(row["id"]), row)


@st.dialog("Cadastrar fornecedor", width="large")
def _dialog_novo_fornecedor() -> None:
    with st.form("novo_forn"):
        c1, c2 = st.columns(2)
        nome = c1.text_input("Nome *")
        documento = c2.text_input("CNPJ")
        telefone = c1.text_input("Telefone")
        email = c2.text_input("E-mail")
        endereco = _campos_endereco()
        submitted, cancelled = _botoes_form()
        if cancelled:
            st.rerun()
        if submitted:
            if not nome.strip():
                st.error("Informe o nome.")
            else:
                try:
                    cadastro.criar_fornecedor(
                        nome, documento=documento, telefone=telefone, email=email, **endereco
                    )
                    st.success("Fornecedor cadastrado.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))


@st.dialog("Editar fornecedor", width="large")
def _dialog_editar_fornecedor(fid: str, row) -> None:
    with st.form("edit_forn"):
        c1, c2 = st.columns(2)
        n = c1.text_input("Nome *", value=fmt.texto(row["nome"]))
        d = c2.text_input("CNPJ", value=fmt.texto(row.get("documento")))
        t = c1.text_input("Telefone", value=fmt.texto(row.get("telefone")))
        e = c2.text_input("E-mail", value=fmt.texto(row.get("email")))
        en = _campos_endereco(row)
        ativo = st.checkbox("Ativo", value=bool(row["ativo"]))
        submitted, cancelled = _botoes_form()
        if cancelled:
            st.rerun()
        if submitted:
            if not n.strip():
                st.error("Informe o nome.")
            else:
                cadastro.atualizar_fornecedor(
                    fid, nome=n, documento=d, telefone=t, email=e, ativo=ativo, **en
                )
                st.success("Fornecedor atualizado.")
                st.rerun()


def _fornecedores() -> None:
    top_l, top_r = st.columns([3, 1], vertical_alignment="bottom")
    with top_l:
        situacao = st.selectbox("Situação", const.SITUACAO, key="forn_f")
    with top_r:
        if st.button(
            "Cadastrar fornecedor", type="primary", use_container_width=True, key="btn_novo_forn"
        ):
            _dialog_novo_fornecedor()

    df = cadastro.listar_fornecedores(apenas_ativos=(situacao == "Ativos"))
    df = _filtrar_situacao(df, situacao)

    if df.empty:
        comp.empty_state("Nenhum fornecedor", "Clique em Cadastrar fornecedor para começar.")
        return

    row = comp.select_row(df, const.COLS_PESSOA, key=f"forn_table_{situacao}")
    if row is None:
        st.caption("Selecione uma linha para editar.")
        return
    if st.button("Editar fornecedor", type="primary", key="btn_edit_forn"):
        _dialog_editar_fornecedor(str(row["id"]), row)


def _categorias_labels() -> list[str]:
    return const.labels_de(cadastro.CATEGORIAS, const.CATEGORIA_LABEL)


_TIPOS_FOTO = ["jpg", "jpeg", "png", "webp"]


def _campo_foto(key: str):
    if not storage.upload_habilitado():
        st.caption("Envio de fotos indisponível: configure SUPABASE_URL e SUPABASE_SERVICE_KEY.")
        return None
    return st.file_uploader("Foto do produto", type=_TIPOS_FOTO, key=key)


def _salvar_foto(produto_id: str, arquivo, caminho_anterior: str | None = None) -> str | None:
    if arquivo is None:
        return None
    caminho = storage.salvar_foto_produto(produto_id, arquivo.getvalue(), caminho_anterior)
    cadastro.atualizar_produto(produto_id, foto_path=caminho)
    return caminho


@st.dialog("Cadastrar produto", width="large")
def _dialog_novo_produto() -> None:
    with st.form("novo_prod"):
        c1, c2, c3 = st.columns(3)
        nome = c1.text_input("Nome *")
        categoria = c2.selectbox("Categoria", _categorias_labels())
        unidade = c3.text_input("Unidade", value="UN")
        descricao = st.text_input("Descrição")
        c1, c2, c3 = st.columns(3)
        custo = c1.number_input("Preço de custo", min_value=0.0, step=0.01)
        atacado = c2.number_input("Preço atacado", min_value=0.0, step=0.01)
        revenda = c3.number_input("Preço revenda", min_value=0.0, step=0.01)
        c1, c2 = st.columns(2)
        estoque = c1.number_input("Estoque inicial", min_value=0.0, step=1.0)
        minimo = c2.number_input("Estoque mínimo", min_value=0.0, step=1.0)
        foto = _campo_foto("novo_prod_foto")
        submitted, cancelled = _botoes_form()
        if cancelled:
            st.rerun()
        if submitted:
            if not nome.strip():
                st.error("Informe o nome.")
            else:
                try:
                    produto = cadastro.criar_produto(
                        nome,
                        const.codigo_de(categoria, const.CATEGORIA_LABEL),
                        descricao,
                        unidade,
                        custo,
                        atacado,
                        revenda,
                        estoque,
                        minimo,
                    )
                    try:
                        _salvar_foto(str(produto["id"]), foto)
                    except Exception as e:
                        st.warning(f"Produto cadastrado, mas a foto não foi enviada: {e}")
                        return
                    st.success("Produto cadastrado.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))


@st.dialog("Editar produto", width="large")
def _dialog_editar_produto(pid: str, row) -> None:
    labels = _categorias_labels()
    atual = const.CATEGORIA_LABEL.get(str(row["categoria"]), labels[0])
    foto_atual = fmt.texto(row.get("foto_path")) or None
    with st.form("edit_prod"):
        c1, c2, c3 = st.columns(3)
        n = c1.text_input("Nome *", value=fmt.texto(row["nome"]))
        cat = c2.selectbox(
            "Categoria",
            labels,
            index=labels.index(atual) if atual in labels else 0,
        )
        uni = c3.text_input("Unidade", value=fmt.texto(row.get("unidade")) or "UN")
        desc = st.text_input("Descrição", value=fmt.texto(row.get("descricao")))
        c1, c2, c3, c4 = st.columns(4)
        pc = c1.number_input("Preço de custo", min_value=0.0, value=float(row["preco_custo"]), step=0.01)
        pa = c2.number_input(
            "Preço atacado", min_value=0.0, value=float(row["preco_atacado"]), step=0.01
        )
        pr = c3.number_input(
            "Preço revenda", min_value=0.0, value=float(row["preco_revenda"]), step=0.01
        )
        em = c4.number_input(
            "Estoque mínimo", min_value=0.0, value=float(row["estoque_minimo"]), step=1.0
        )
        c_img, c_up = st.columns([1, 3])
        url_atual = storage.url_publica(foto_atual)
        if url_atual:
            c_img.image(url_atual, use_container_width=True)
        else:
            c_img.caption("Sem foto")
        with c_up:
            foto = _campo_foto("edit_prod_foto")
            remover_foto = bool(foto_atual) and st.checkbox("Remover foto atual")
        ativo = st.checkbox("Ativo", value=bool(row["ativo"]))
        submitted, cancelled = _botoes_form()
        if cancelled:
            st.rerun()
        if submitted:
            if not n.strip():
                st.error("Informe o nome.")
            else:
                cadastro.atualizar_produto(
                    pid,
                    nome=n,
                    categoria=const.codigo_de(cat, const.CATEGORIA_LABEL),
                    descricao=desc,
                    unidade=uni,
                    preco_custo=pc,
                    preco_atacado=pa,
                    preco_revenda=pr,
                    estoque_minimo=em,
                    ativo=ativo,
                )
                try:
                    if foto is not None:
                        _salvar_foto(pid, foto, foto_atual)
                    elif remover_foto:
                        storage.remover(foto_atual)
                        cadastro.atualizar_produto(pid, foto_path=None)
                except Exception as e:
                    st.warning(f"Produto atualizado, mas a foto não foi alterada: {e}")
                    return
                st.success("Produto atualizado.")
                st.rerun()


def _produtos() -> None:
    c_f1, c_f2, c_f3 = st.columns([2, 2, 1], vertical_alignment="bottom")
    with c_f1:
        situacao = st.selectbox("Situação", const.SITUACAO, key="prod_f")
    with c_f2:
        cat_f = st.selectbox("Categoria", ["Todas"] + _categorias_labels(), key="prod_cat_f")
    with c_f3:
        if st.button("Cadastrar produto", type="primary", use_container_width=True, key="btn_novo_prod"):
            _dialog_novo_produto()

    categoria = None if cat_f == "Todas" else const.codigo_de(cat_f, const.CATEGORIA_LABEL)
    df = cadastro.listar_produtos(apenas_ativos=(situacao == "Ativos"), categoria=categoria)
    df = _filtrar_situacao(df, situacao)

    if df.empty:
        comp.empty_state("Nenhum produto", "Clique em Cadastrar produto para começar.")
        return

    row = comp.select_row(df, const.COLS_PRODUTO, key=f"prod_table_{situacao}_{cat_f}")
    if row is None:
        st.caption("Selecione uma linha para editar.")
        return
    if st.button("Editar produto", type="primary", key="btn_edit_prod"):
        _dialog_editar_produto(str(row["id"]), row)
