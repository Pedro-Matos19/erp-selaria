from __future__ import annotations

import pandas as pd

from services.storage import url_publica
from services.validacao import link_whatsapp
from ui.constantes import CODE_MAPS


def rotulo_produto(nome: str, estoque, unidade: str | None) -> str:
    return f"{nome} · {format_qty(estoque)} {unidade or 'UN'}"


def format_brl(value) -> str:
    if _is_blank(value):
        return ""
    numero = float(value)
    sinal = "-" if numero < 0 else ""
    inteiro, frac = f"{abs(numero):.2f}".split(".")
    milhar = f"{int(inteiro):,}".replace(",", ".")
    return f"{sinal}R$ {milhar},{frac}"


def format_qty(value) -> str:
    if _is_blank(value):
        return ""
    numero = float(value)
    if abs(numero - round(numero)) < 1e-9:
        return str(int(round(numero)))
    texto = f"{numero:.3f}".rstrip("0").rstrip(".")
    return texto.replace(".", ",")


def format_date(value) -> str:
    if _is_blank(value):
        return ""
    if hasattr(value, "strftime"):
        return value.strftime("%d/%m/%Y")
    texto = str(value)[:10]
    if len(texto) == 10 and texto[4] == "-" and texto[7] == "-":
        ano, mes, dia = texto.split("-")
        return f"{dia}/{mes}/{ano}"
    return str(value)


def format_datetime(value) -> str:
    if _is_blank(value):
        return ""
    if hasattr(value, "strftime"):
        return value.strftime("%d/%m/%Y %H:%M")
    texto = str(value).replace("T", " ")
    if len(texto) >= 16 and texto[4] == "-" and texto[7] == "-":
        ano, mes, dia = texto[:10].split("-")
        return f"{dia}/{mes}/{ano} {texto[11:16]}"
    return format_date(value)


def _is_blank(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() in {"", "None", "nan", "NaN", "NaT"}
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _format_cell(value, kind: str):
    if kind == "image":
        return None if _is_blank(value) else url_publica(str(value))
    if kind == "whatsapp":
        return None if _is_blank(value) else link_whatsapp(str(value))
    if kind == "money":
        return format_brl(value)
    if kind == "qty":
        return format_qty(value)
    if kind == "date":
        return format_date(value)
    if kind == "datetime":
        return format_datetime(value)
    if kind == "bool":
        if _is_blank(value):
            return ""
        return "Sim" if bool(value) else "Não"
    if kind in CODE_MAPS:
        if _is_blank(value):
            return ""
        codigo = str(value)
        mapa = CODE_MAPS[kind]
        if codigo in mapa:
            return mapa[codigo]
        return codigo.replace("_", " ").title()
    if _is_blank(value):
        return ""
    return str(value)


def present(df: pd.DataFrame, columns: list[tuple[str, str, str]]) -> pd.DataFrame:
    dados: dict[str, list[str]] = {}
    for field, label, kind in columns:
        if field not in df.columns:
            continue
        dados[label] = [_format_cell(v, kind) for v in df[field].tolist()]
    return pd.DataFrame(dados)


def codigo(value) -> str:
    if _is_blank(value):
        return ""
    return str(value)


def texto(value) -> str:
    if _is_blank(value):
        return ""
    return str(value)


def legenda(value, kind: str) -> str:
    return _format_cell(value, kind)
