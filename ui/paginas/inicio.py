from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

from services import estoque, financeiro, operacional
from ui import componentes as comp, constantes as const, formatacao as fmt

_FUSO = ZoneInfo("America/Recife")
_DIAS = ("Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado", "Domingo")
_MESES = (
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
)


def _saudacao(agora: datetime) -> str:
    if agora.hour < 12:
        return "Bom dia"
    if agora.hour < 18:
        return "Boa tarde"
    return "Boa noite"


def _data_extenso(agora: datetime) -> str:
    return f"{_DIAS[agora.weekday()]}, {agora.day} de {_MESES[agora.month - 1]} de {agora.year}"


def render(user: dict) -> None:
    agora = datetime.now(_FUSO)
    nome = "S. Horizonte"
    titulo = f"{_saudacao(agora)}, {nome}"
    comp.page_header(titulo, _data_extenso(agora))

    resumo = financeiro.resumo_financeiro()
    baixos = estoque.listar_saldos(abaixo_minimo=True)
    ordens = operacional.listar_ordens()
    abertas = ordens.iloc[0:0]
    if not ordens.empty:
        abertas = ordens[ordens["status"].astype(str).isin(["Aberta", "Em_andamento"])]

    n_os = int(len(abertas))
    n_min = 0 if baixos.empty else int(len(baixos))

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        comp.summary_card("os", "Ordens em aberto", str(n_os),
                          "alert" if n_os else "default", "Ver ordens", "Operacional")
    with c2:
        comp.summary_card("min", "Produtos abaixo do mínimo", str(n_min),
                          "alert" if n_min else "default", "Ver estoque", "Estoque")
    with c3:
        comp.summary_card("pagar", "A pagar", fmt.format_brl(resumo["a_pagar"]),
                          "default", "Ver contas a pagar", "Financeiro")
    with c4:
        comp.summary_card("receber", "A receber", fmt.format_brl(resumo["a_receber"]),
                          "default", "Ver contas a receber", "Financeiro")

    if abertas.empty and baixos.empty:
        st.write("")
        comp.empty_state(
            "Tudo em dia",
            "Nenhuma ordem de serviço aberta e nenhum produto abaixo do estoque mínimo.",
        )
        return

    if not abertas.empty:
        comp.section_title("Ordens em aberto", n_os)
        comp.show_frame(abertas, const.COLS_OS_HOME)
    if not baixos.empty:
        comp.section_title("Abaixo do mínimo", n_min)
        comp.show_frame(baixos, const.COLS_SALDO_HOME)
