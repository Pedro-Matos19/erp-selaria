from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable

import pandas as pd
import streamlit as st

from services import cadastro, financeiro
from ui import componentes as comp, constantes as const, formatacao as fmt
from ui.auth import current_email

_COR_ENTRADA = "#7DBF73"
_COR_SAIDA = "#F07C72"


@dataclass(frozen=True)
class _Lado:
    prefix: str
    entidade: str
    titulo_nova: str
    listar: Callable
    colunas: list
    categorias: list[str]
    criar: Callable
    atualizar: Callable
    quitar: Callable
    cancelar: Callable
    msg_nova: str
    rotulo_baixa: str
    msg_baixa: str
    vazio: str
    parte: str  # "Fornecedor" ou "Cliente"


_PAGAR = _Lado(
    prefix="pagar", entidade="conta_pagar", titulo_nova="Nova despesa",
    listar=financeiro.listar_contas_pagar, colunas=const.COLS_PAGAR,
    categorias=financeiro.CATEGORIAS_PAGAR_AVULSAS, criar=financeiro.criar_conta_pagar,
    atualizar=financeiro.atualizar_conta_pagar, quitar=financeiro.pagar_conta,
    cancelar=financeiro.cancelar_conta_pagar, msg_nova="Despesa lançada.",
    rotulo_baixa="Registrar pagamento",
    msg_baixa="Pagamento registrado.", vazio="Nenhuma conta a pagar", parte="Fornecedor",
)
_RECEBER = _Lado(
    prefix="receber", entidade="conta_receber", titulo_nova="Nova receita",
    listar=financeiro.listar_contas_receber, colunas=const.COLS_RECEBER,
    categorias=financeiro.CATEGORIAS_RECEBER_AVULSAS, criar=financeiro.criar_conta_receber,
    atualizar=financeiro.atualizar_conta_receber, quitar=financeiro.receber_conta,
    cancelar=financeiro.cancelar_conta_receber, msg_nova="Receita lançada.",
    rotulo_baixa="Registrar recebimento",
    msg_baixa="Recebimento registrado.", vazio="Nenhuma conta a receber", parte="Cliente",
)


def render() -> None:
    comp.page_header("Financeiro")

    try:
        resumo = financeiro.resumo_financeiro()
    except Exception as e:
        st.error(f"Erro ao carregar o resumo: {comp.mensagem_de_erro(e)}")
        return

    def tom(valor: float, alerta: bool = False) -> str:
        if valor < 0:
            return "negative"
        return "alert" if alerta and valor > 0 else "default"

    comp.metric_cards(
        [
            ("Saldo em caixa", fmt.format_brl(resumo["saldo_caixa"]), tom(resumo["saldo_caixa"]),
             "Dinheiro que já entrou menos o que já saiu. É o caixa realizado."),
            ("A receber", fmt.format_brl(resumo["a_receber"]), "default",
             "Contas de clientes ainda em aberto, de vendas e de serviços."),
            ("A pagar", fmt.format_brl(resumo["a_pagar"]), "default",
             "Contas de fornecedores e despesas que ainda não foram pagas."),
            ("Saldo projetado", fmt.format_brl(resumo["saldo_projetado"]),
             tom(resumo["saldo_projetado"]),
             "Saldo em caixa, mais o que falta receber, menos o que falta pagar."),
            ("Recebimentos atrasados", fmt.format_brl(resumo["vencido_receber"]),
             tom(resumo["vencido_receber"], alerta=True),
             "Valores a receber cujo vencimento já passou."),
            ("Pagamentos atrasados", fmt.format_brl(resumo["vencido_pagar"]),
             tom(resumo["vencido_pagar"], alerta=True),
             "Valores a pagar cujo vencimento já passou."),
            ("Recebido no mês", fmt.format_brl(resumo["recebido_mes"]), "default",
             "O que entrou no caixa neste mês."),
            ("Pago no mês", fmt.format_brl(resumo["pago_mes"]), "default",
             "O que saiu do caixa neste mês."),
        ]
    )

    tab_pagar, tab_receber, tab_fluxo = st.tabs(
        ["Contas a pagar", "Contas a receber", "Fluxo de caixa"]
    )
    with tab_pagar:
        _contas(_PAGAR)
    with tab_receber:
        _contas(_RECEBER)
    with tab_fluxo:
        _fluxo_caixa()


# ---------------------------------------------------------------------------
# Contas
# ---------------------------------------------------------------------------

def _contas(lado: _Lado) -> None:
    top_l, top_r = st.columns([3, 1], vertical_alignment="bottom")
    with top_l:
        filtro = st.selectbox("Status", const.STATUS_FIN, key=f"{lado.prefix}_f")
    with top_r:
        if st.button(lado.titulo_nova, type="primary", use_container_width=True,
                     key=f"{lado.prefix}_nova"):
            if lado is _PAGAR:
                _dialog_nova_despesa()
            else:
                _dialog_nova_receita()

    codigo = const.status_fin_codigo(filtro)
    df = lado.listar(None if codigo == "todos" else codigo)
    if df.empty:
        comp.empty_state(lado.vazio, "Nada para mostrar neste filtro.")
        return

    row = comp.select_row(df, lado.colunas, key=f"{lado.prefix}_table_{filtro}")
    if row is None:
        return

    origem = "gerada automaticamente" if bool(row["vinculada"]) else "lançamento avulso"
    st.caption(f"{row['descricao']} · {fmt.format_brl(row['valor'])} · {origem}")
    comp.historico_documento(lado.entidade, str(row["id"]))
    if fmt.codigo(row["status"]) != "Aberto":
        st.caption("Esta conta não está aberta.")
        return

    c0, c1, c2, _ = st.columns([1, 1.3, 1, 0.7])
    if c0.button("Editar conta", key=f"{lado.prefix}_edit", use_container_width=True):
        _dialog_editar_conta(lado, row)
    if c1.button(lado.rotulo_baixa, type="primary", key=f"{lado.prefix}_pay",
                 use_container_width=True):
        _dialog_baixa(lado, row)
    if c2.button("Cancelar conta", key=f"{lado.prefix}_cancel", use_container_width=True):
        conta_id = str(row["id"])
        comp.dialog_cancelar(
            f"{row['descricao']} · {fmt.format_brl(row['valor'])}",
            lambda motivo: lado.cancelar(conta_id, motivo, current_email()),
            "Conta cancelada.",
        )


def _form_nova_conta(lado: _Lado) -> None:
    if lado is _PAGAR:
        partes = cadastro.listar_fornecedores()
        st.caption("Compras de mercadoria entram pelo módulo Compras, com entrada no estoque.")
    else:
        partes = cadastro.listar_clientes()
        st.caption("Vendas e serviços entram pelos módulos Vendas e Operacional.")
    opcoes = {"Nenhum": None}
    if not partes.empty:
        opcoes.update(const.mapa_rotulos([(str(r["nome"]), str(r["id"])) for _, r in partes.iterrows()]))

    with st.form(f"{lado.prefix}_nova_form"):
        descricao = st.text_input("Descrição *", placeholder="Ex.: Aluguel de dezembro")
        c1, c2 = st.columns(2)
        categoria = c1.selectbox("Categoria", lado.categorias)
        parte = c2.selectbox(f"{lado.parte} (opcional)", list(opcoes.keys()))
        c1, c2 = st.columns(2)
        valor = c1.number_input("Valor *", min_value=0.0, step=10.0)
        vencimento = c2.date_input("Vencimento", value=date.today(), format="DD/MM/YYYY")
        col_ok, col_cancel = st.columns(2)
        salvar = col_ok.form_submit_button("Lançar", type="primary", use_container_width=True)
        cancelar = col_cancel.form_submit_button("Cancelar", use_container_width=True)
    if cancelar:
        st.rerun()
    if salvar:
        try:
            lado.criar(descricao, valor, vencimento, categoria, opcoes[parte],
                       usuario_email=current_email())
            comp.sucesso_e_recarregar(lado.msg_nova)
        except Exception as e:
            comp.erro(e)


@st.dialog("Nova despesa", width="large")
def _dialog_nova_despesa() -> None:
    _form_nova_conta(_PAGAR)


@st.dialog("Nova receita", width="large")
def _dialog_nova_receita() -> None:
    _form_nova_conta(_RECEBER)


@st.dialog("Registrar baixa")
def _dialog_baixa(lado: _Lado, row) -> None:
    st.write(f"{row['descricao']} · **{fmt.format_brl(row['valor'])}**")
    st.caption(f"Vencimento: {fmt.format_date(row['vencimento'])}")
    with st.form(f"{lado.prefix}_baixa_{row['id']}"):
        data_baixa = st.date_input(
            "Data do pagamento" if lado is _PAGAR else "Data do recebimento",
            value=date.today(), max_value=date.today(), format="DD/MM/YYYY",
        )
        col_ok, col_cancel = st.columns(2)
        ok = col_ok.form_submit_button("Confirmar", type="primary", use_container_width=True)
        voltar = col_cancel.form_submit_button("Voltar", use_container_width=True)
    if voltar:
        st.rerun()
    if ok:
        try:
            lado.quitar(str(row["id"]), data_baixa, usuario_email=current_email())
            comp.sucesso_e_recarregar(lado.msg_baixa)
        except Exception as e:
            comp.erro(e)


@st.dialog("Editar conta", width="large")
def _dialog_editar_conta(lado: _Lado, row) -> None:
    vinculada = bool(row["vinculada"])
    with st.form(f"{lado.prefix}_edit_form_{row['id']}"):
        descricao = st.text_input("Descrição *", value=fmt.texto(row["descricao"]))
        c1, c2 = st.columns(2)
        valor = c1.number_input(
            "Valor", min_value=0.0, value=float(row["valor"]), step=0.01, disabled=vinculada,
            help="O valor de conta gerada por compra, venda ou ordem de serviço segue o documento de origem."
            if vinculada else None,
        )
        vencimento = c2.date_input(
            "Vencimento", value=comp.como_data(row["vencimento"]), format="DD/MM/YYYY"
        )
        col_ok, col_cancel = st.columns(2)
        salvar = col_ok.form_submit_button("Salvar", type="primary", use_container_width=True)
        cancelar = col_cancel.form_submit_button("Cancelar", use_container_width=True)
    if cancelar:
        st.rerun()
    if salvar:
        try:
            lado.atualizar(
                str(row["id"]), descricao, float(row["valor"]) if vinculada else valor,
                vencimento, usuario_email=current_email(),
            )
            comp.sucesso_e_recarregar("Conta atualizada.")
        except Exception as e:
            comp.erro(e)


# ---------------------------------------------------------------------------
# Fluxo de caixa
# ---------------------------------------------------------------------------

def _rotulo_periodo(valor, agrupamento: str) -> str:
    d = pd.Timestamp(valor)
    if agrupamento == "month":
        return d.strftime("%m/%Y")
    return d.strftime("%d/%m/%Y")


def _fluxo_caixa() -> None:
    hoje = date.today()
    # Últimos 12 meses, incluindo o atual
    inicio_padrao = (pd.Timestamp(hoje).replace(day=1) - pd.DateOffset(months=11)).date()

    c1, c2, c3 = st.columns([1, 1, 1.4], vertical_alignment="bottom")
    inicio = c1.date_input("De", value=inicio_padrao, format="DD/MM/YYYY", key="fx_ini")
    fim = c2.date_input("Até", value=hoje + timedelta(days=30), format="DD/MM/YYYY", key="fx_fim")
    rotulo_ag = c3.radio("Agrupar por", list(financeiro.AGRUPAMENTOS), index=2,
                         horizontal=True, key="fx_ag")
    agrupamento = financeiro.AGRUPAMENTOS[rotulo_ag]

    try:
        df = financeiro.fluxo_caixa(inicio, fim, agrupamento)
    except Exception as e:
        comp.erro(e)
        return

    saldo_inicial = float(df.attrs.get("saldo_inicial", 0.0))
    entradas = float(df["entradas"].sum())
    saidas = float(df["saidas"].sum())
    saldo_final = saldo_inicial + entradas - saidas
    comp.metric_cards(
        [
            ("Saldo inicial", fmt.format_brl(saldo_inicial), "negative" if saldo_inicial < 0 else "default"),
            ("Entradas", fmt.format_brl(entradas), "default"),
            ("Saídas", fmt.format_brl(saidas), "default"),
            ("Saldo final", fmt.format_brl(saldo_final), "negative" if saldo_final < 0 else "default"),
        ]
    )

    if df.empty or (entradas == 0 and saidas == 0 and df["entradas_previstas"].sum() == 0
                    and df["saidas_previstas"].sum() == 0):
        comp.empty_state("Sem movimentação", "Nenhuma entrada ou saída no período escolhido.")
        return

    grafico = pd.DataFrame(
        {
            "Período": [_rotulo_periodo(p, agrupamento) for p in df["periodo"]],
            "Entradas": df["entradas"],
            "Saídas": df["saidas"],
        }
    ).set_index("Período")
    comp.section_title("Entradas e saídas realizadas")
    st.bar_chart(grafico, color=[_COR_ENTRADA, _COR_SAIDA], stack=False, height=280)

    acumulado = pd.DataFrame(
        {
            "Período": [_rotulo_periodo(p, agrupamento) for p in df["periodo"]],
            "Saldo acumulado": df["saldo_acumulado"],
        }
    ).set_index("Período")
    comp.section_title("Saldo acumulado em caixa")
    st.line_chart(acumulado, color="#C9A24A", height=220)

    comp.section_title("Por período")
    comp.show_frame(df, const.COLS_FLUXO)

    col_cat, col_mov = st.columns([1, 1.4])
    with col_cat:
        comp.section_title("Por categoria")
        cat = financeiro.fluxo_por_categoria(inicio, fim)
        if cat.empty:
            st.caption("Nada realizado no período.")
        else:
            comp.show_frame(cat, const.COLS_CAIXA_CATEGORIA)
    with col_mov:
        comp.section_title("Movimentos")
        mov = financeiro.movimentos_caixa(inicio, fim)
        if mov.empty:
            st.caption("Nada realizado no período.")
        else:
            comp.show_frame(mov, const.COLS_CAIXA_MOV)
