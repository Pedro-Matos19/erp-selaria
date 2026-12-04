from __future__ import annotations

import html

import streamlit as st

from services import cadastro, validacao
from ui import componentes as comp, constantes as const, formatacao as fmt
from ui import produto_form as pf
from ui.auth import current_email


def render() -> None:
    comp.page_header("Cadastro")

    tab_cli, tab_forn, tab_prod = st.tabs(["Clientes", "Fornecedores", "Produtos"])

    with tab_cli:
        _clientes()
    with tab_forn:
        _fornecedores()
    with tab_prod:
        _produtos()


_botoes_form = pf.botoes_form

_CAMPOS_TEXTO = (
    "nome", "documento", "telefone", "email",
    "cep", "logradouro", "numero", "complemento", "bairro", "cidade", "estado",
)
_ENDERECO_DO_CEP = ("logradouro", "bairro", "cidade", "estado")
_UFS = ("",) + const.UFS
_DOCUMENTO = {
    # tipo: (máscara, placeholder — o JS de ui/estilos.py reconhece o campo por ele)
    "CPF": (validacao.MASCARA_CPF, "000.000.000-00"),
    "CNPJ": (validacao.MASCARA_CNPJ, "00.000.000/0000-00"),
}
_TIPOS = {
    "cliente": {
        "tabela": "clientes",
        "doc_padrao": "CPF",
        "criar": cadastro.criar_cliente,
        "atualizar": cadastro.atualizar_cliente,
    },
    "fornecedor": {
        "tabela": "fornecedores",
        "doc_padrao": "CNPJ",
        "criar": cadastro.criar_fornecedor,
        "atualizar": cadastro.atualizar_fornecedor,
    },
}
_VALIDADORES = {
    "documento": validacao.validar_documento,
    "telefone": validacao.validar_telefone,
    "email": validacao.validar_email,
    "cep": validacao.validar_cep,
}


def _k(prefixo: str, campo: str) -> str:
    return f"{prefixo}_{campo}"


def _erros(prefixo: str) -> dict[str, str]:
    return st.session_state.setdefault(_k(prefixo, "_erros"), {})


def _avisos(prefixo: str) -> dict[str, tuple[str, str]]:
    """campo -> (classe css, texto) para mensagens que não bloqueiam o salvamento."""
    return st.session_state.setdefault(_k(prefixo, "_avisos"), {})


def _originais(prefixo: str) -> dict[str, str]:
    return st.session_state.get(_k(prefixo, "_orig"), {})


def _preparar_form(prefixo: str, row=None) -> None:
    """Carrega os valores no estado antes de abrir o diálogo (zera o que sobrou do anterior)."""
    orig = {c: (fmt.texto(row.get(c)) if row is not None else "") for c in _CAMPOS_TEXTO}
    st.session_state[_k(prefixo, "doc_tipo")] = (
        validacao.tipo_documento(orig["documento"]) or _TIPOS[prefixo.split("_")[0]]["doc_padrao"]
    )
    orig["estado"] = orig["estado"].upper() if orig["estado"].upper() in _UFS else ""
    for campo, valor in orig.items():
        st.session_state[_k(prefixo, campo)] = valor
    st.session_state[_k(prefixo, "ativo")] = bool(row["ativo"]) if row is not None else True
    st.session_state[_k(prefixo, "_orig")] = orig if row is not None else {}
    st.session_state[_k(prefixo, "_erros")] = {}
    st.session_state[_k(prefixo, "_avisos")] = {}


def _ao_mudar(prefixo: str, campo: str, tipo: str, registro_id: str | None) -> None:
    """Formata o campo ao sair dele e guarda o erro, se houver."""
    chave = _k(prefixo, campo)
    erros, avisos = _erros(prefixo), _avisos(prefixo)
    erros.pop(campo, None)
    avisos.pop(campo, None)
    bruto = str(st.session_state.get(chave) or "").strip()
    if bruto and bruto == _originais(prefixo).get(campo, "").strip():
        return
    try:
        if campo == "documento":
            doc_tipo = st.session_state.get(_k(prefixo, "doc_tipo"))
            valor = validacao.validar_documento(
                bruto, aceita_cpf=doc_tipo != "CNPJ", aceita_cnpj=doc_tipo != "CPF"
            )
        else:
            valor = _VALIDADORES[campo](bruto)
    except ValueError as e:
        erros[campo] = str(e)
        return
    st.session_state[chave] = valor
    if not valor:
        return

    if campo == "documento":
        try:
            dono = cadastro.documento_em_uso(_TIPOS[tipo]["tabela"], valor, registro_id)
        except Exception:
            dono = None
        if dono:
            erros[campo] = f"Documento já cadastrado para {dono}."
    elif campo == "email":
        sugestao = validacao.sugerir_email(valor)
        if sugestao:
            avisos[campo] = ("sh-aviso", f"Você quis dizer {sugestao}?")
            st.session_state[_k(prefixo, "_sugestao_email")] = sugestao
    elif campo == "cep":
        _preencher_pelo_cep(prefixo, valor)


def _ao_trocar_doc(prefixo: str, tipo: str, registro_id: str | None) -> None:
    """Reaproveita o que já foi digitado no formato do novo tipo."""
    chave = _k(prefixo, "documento")
    mascara = _DOCUMENTO[st.session_state[_k(prefixo, "doc_tipo")]][0]
    st.session_state[chave] = validacao.aplicar_mascara(st.session_state.get(chave), mascara)
    _erros(prefixo).pop("documento", None)
    if st.session_state[chave]:
        _ao_mudar(prefixo, "documento", tipo, registro_id)


def _preencher_pelo_cep(prefixo: str, cep: str) -> None:
    try:
        endereco = validacao.buscar_cep(cep)
    except validacao.CepIndisponivel as e:
        _avisos(prefixo)["cep"] = ("sh-aviso", str(e))
        return
    if endereco is None:
        _erros(prefixo)["cep"] = "CEP não encontrado nos Correios."
        return
    for campo in _ENDERECO_DO_CEP:
        valor = endereco.get(campo, "")
        st.session_state[_k(prefixo, campo)] = valor if campo != "estado" or valor in _UFS else ""
    falta = "rua e número" if not endereco.get("logradouro") else "número"
    _avisos(prefixo)["cep"] = (
        "",
        f"{endereco.get('cidade')}/{endereco.get('estado')} encontrado. Falta preencher {falta}.",
    )


def _usar_sugestao_email(prefixo: str) -> None:
    st.session_state[_k(prefixo, "email")] = st.session_state.pop(
        _k(prefixo, "_sugestao_email"), st.session_state.get(_k(prefixo, "email"), "")
    )
    _avisos(prefixo).pop("email", None)


def _mensagem(prefixo: str, campo: str, alvo=st) -> None:
    erro = _erros(prefixo).get(campo)
    if erro:
        classe, texto = "sh-erro", erro
    elif campo in _avisos(prefixo):
        classe, texto = _avisos(prefixo)[campo]
    else:
        return
    alvo.markdown(
        f'<p class="sh-campo-msg {classe}">{html.escape(texto)}</p>', unsafe_allow_html=True
    )


def _input(alvo, prefixo: str, campo: str, label: str, tipo: str, registro_id, **kw) -> None:
    extra = {}
    if campo in _VALIDADORES:
        extra = {"on_change": _ao_mudar, "args": (prefixo, campo, tipo, registro_id)}
    alvo.text_input(label, key=_k(prefixo, campo), **extra, **kw)
    _mensagem(prefixo, campo, alvo)


def _form_pessoa(tipo: str, row=None) -> None:
    with st.container(key="sh_form_pessoa"):
        _campos_pessoa(tipo, row)


def _campos_pessoa(tipo: str, row=None) -> None:
    cfg = _TIPOS[tipo]
    registro_id = str(row["id"]) if row is not None else None
    prefixo = f"{tipo}_{registro_id or 'novo'}"

    c1, c2 = st.columns(2)
    _input(c1, prefixo, "nome", "Nome *", tipo, registro_id)
    with c2:
        c_tipo, c_doc = st.columns([1, 2.2])
        doc_tipo = c_tipo.segmented_control(
            "Documento", list(_DOCUMENTO), required=True, key=_k(prefixo, "doc_tipo"),
            on_change=_ao_trocar_doc, args=(prefixo, tipo, registro_id),
        )
        mascara, placeholder = _DOCUMENTO[doc_tipo]
        _input(
            c_doc, prefixo, "documento", doc_tipo, tipo, registro_id,
            placeholder=placeholder, max_chars=len(mascara),
        )
    _input(c1, prefixo, "telefone", "Telefone", tipo, registro_id, placeholder="(87) 99900-1122")
    _input(c2, prefixo, "email", "E-mail", tipo, registro_id, placeholder="nome@dominio.com")
    if _k(prefixo, "_sugestao_email") in st.session_state and "email" in _avisos(prefixo):
        c2.button(
            "Usar sugestão", type="tertiary", key=_k(prefixo, "btn_sug"),
            on_click=_usar_sugestao_email, args=(prefixo,),
        )

    comp.section_title("Endereço")
    c1, c2, c3 = st.columns([1.2, 3, 1])
    _input(
        c1, prefixo, "cep", "CEP", tipo, registro_id,
        placeholder="00000-000", help="Digite o CEP e aperte Enter: rua, bairro e cidade vêm sozinhos.",
    )
    _input(c2, prefixo, "logradouro", "Logradouro (rua, avenida...)", tipo, registro_id)
    _input(c3, prefixo, "numero", "Número", tipo, registro_id)
    c1, c2 = st.columns(2)
    _input(c1, prefixo, "complemento", "Complemento", tipo, registro_id)
    _input(c2, prefixo, "bairro", "Bairro", tipo, registro_id)
    c1, c2 = st.columns([3, 1])
    _input(c1, prefixo, "cidade", "Cidade", tipo, registro_id)
    c2.selectbox("Estado (UF)", _UFS, key=_k(prefixo, "estado"))
    if row is not None:
        st.checkbox("Ativo", key=_k(prefixo, "ativo"))

    col_ok, col_cancel = st.columns(2)
    salvar = col_ok.button("Salvar", type="primary", use_container_width=True, key=_k(prefixo, "ok"))
    if col_cancel.button("Cancelar", use_container_width=True, key=_k(prefixo, "cancel")):
        st.rerun()
    if not salvar:
        return

    dados = {c: st.session_state.get(_k(prefixo, c), "") for c in _CAMPOS_TEXTO}
    try:
        if row is None:
            nome = dados.pop("nome")
            cfg["criar"](nome, **dados)
        else:
            cfg["atualizar"](
                registro_id,
                anterior=_originais(prefixo),
                ativo=bool(st.session_state.get(_k(prefixo, "ativo"))),
                **dados,
            )
    except cadastro.DadosInvalidos as e:
        st.session_state[_k(prefixo, "_erros")] = dict(e.erros)
        st.rerun(scope="fragment")
    except Exception as e:
        comp.erro(e)
        return
    nome = str(dados.get("nome") or st.session_state.get(_k(prefixo, "nome")) or "").strip()
    acao = "cadastrado" if row is None else "atualizado"
    comp.sucesso_e_recarregar(f"{tipo.capitalize()} {nome} {acao}.")


def _filtrar_situacao(df, situacao: str):
    if situacao == "Inativos" and not df.empty:
        return df[df["ativo"].eq(False)]
    return df


@st.dialog("Cadastrar cliente", width="large")
def _dialog_novo_cliente() -> None:
    _form_pessoa("cliente")


@st.dialog("Editar cliente", width="large")
def _dialog_editar_cliente(row) -> None:
    _form_pessoa("cliente", row)


@st.dialog("Cadastrar fornecedor", width="large")
def _dialog_novo_fornecedor() -> None:
    _form_pessoa("fornecedor")


@st.dialog("Editar fornecedor", width="large")
def _dialog_editar_fornecedor(row) -> None:
    _form_pessoa("fornecedor", row)


def _lista_pessoas(tipo: str) -> None:
    rotulo = tipo.capitalize()
    plural = "clientes" if tipo == "cliente" else "fornecedores"
    listar = cadastro.listar_clientes if tipo == "cliente" else cadastro.listar_fornecedores
    abrir_novo = _dialog_novo_cliente if tipo == "cliente" else _dialog_novo_fornecedor
    abrir_edicao = _dialog_editar_cliente if tipo == "cliente" else _dialog_editar_fornecedor

    top_l, top_r = st.columns([3, 1], vertical_alignment="bottom")
    with top_l:
        situacao = st.selectbox("Situação", const.SITUACAO, key=f"{tipo}_situacao")
    with top_r:
        if st.button(
            f"Cadastrar {tipo}", type="primary", use_container_width=True, key=f"btn_novo_{tipo}"
        ):
            _preparar_form(f"{tipo}_novo")
            abrir_novo()

    df = listar(apenas_ativos=(situacao == "Ativos"))
    df = _filtrar_situacao(df, situacao)

    if df.empty:
        comp.empty_state(f"Nenhum {tipo}", f"Clique em Cadastrar {tipo} para começar.")
        return

    row = comp.select_row(df, const.COLS_PESSOA, key=f"{plural}_table_{situacao}")
    if row is None:
        st.caption("Selecione uma linha para editar.")
        return
    c_edit, c_zap, _ = st.columns([1, 1, 2])
    if c_edit.button(f"Editar {tipo}", type="primary", key=f"btn_edit_{tipo}", use_container_width=True):
        _preparar_form(f"{tipo}_{row['id']}", row)
        abrir_edicao(row)
    zap = validacao.link_whatsapp(fmt.texto(row.get("telefone")))
    if zap:
        c_zap.link_button("Abrir WhatsApp", zap, use_container_width=True)


def _clientes() -> None:
    _lista_pessoas("cliente")


def _fornecedores() -> None:
    _lista_pessoas("fornecedor")


_categorias_labels = pf.categorias_labels


@st.dialog("Cadastrar produto", width="large")
def _dialog_novo_produto() -> None:
    with st.form("novo_prod"):
        c1, c2, c3 = st.columns(3)
        nome = c1.text_input("Nome *")
        categoria = c2.selectbox("Categoria", _categorias_labels())
        unidade = c3.text_input("Unidade", value="UN")
        c1, c2 = st.columns([2, 1])
        descricao = c1.text_input("Descrição")
        localizacao = c2.text_input(
            "Localização", placeholder="Ex.: A-03", help="Prateleira, corredor ou depósito."
        )
        c1, c2, c3 = st.columns(3)
        custo = c1.number_input("Preço de custo", min_value=0.0, step=0.01)
        atacado = c2.number_input("Preço atacado", min_value=0.0, step=0.01)
        revenda = c3.number_input("Preço revenda", min_value=0.0, step=0.01)
        c1, c2 = st.columns(2)
        estoque = c1.number_input("Estoque inicial", min_value=0.0, step=1.0)
        minimo = c2.number_input("Estoque mínimo", min_value=0.0, step=1.0)
        foto = pf.campo_foto("novo_prod_foto")
        submitted, cancelled = _botoes_form()
        if cancelled:
            st.rerun()
        if submitted:
            if not nome.strip():
                comp.erro("Informe o nome.")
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
                        usuario_email=current_email(),
                        localizacao=localizacao,
                    )
                    try:
                        pf.salvar_foto(str(produto["id"]), foto)
                    except Exception as e:
                        comp.sucesso_e_recarregar(
                            f"Produto cadastrado, mas a foto não foi enviada: {e}", "aviso"
                        )
                    comp.sucesso_e_recarregar("Produto cadastrado.")
                except Exception as e:
                    comp.erro(e)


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
        pf.dialog_editar_produto(str(row["id"]))
