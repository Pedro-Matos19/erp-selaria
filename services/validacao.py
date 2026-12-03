"""Validação e formatação de dados brasileiros (CPF, CNPJ, telefone, e-mail, CEP).

Cada `validar_*` devolve o valor já formatado ou levanta `ValueError` com uma
mensagem pronta para o usuário. Valores vazios voltam como "".
"""
from __future__ import annotations

import difflib
import re

import requests

# ---------------------------------------------------------------- utilitários


def so_digitos(valor: str | None) -> str:
    return re.sub(r"\D", "", valor or "")


def _alfanum(valor: str | None) -> str:
    return re.sub(r"[^0-9A-Za-z]", "", valor or "").upper()


def _todos_iguais(texto: str) -> bool:
    return len(set(texto)) == 1


# ------------------------------------------------------------------- CPF/CNPJ


def cpf_valido(cpf: str) -> bool:
    d = so_digitos(cpf)
    if len(d) != 11 or _todos_iguais(d):
        return False
    for tamanho in (9, 10):
        soma = sum(int(d[i]) * (tamanho + 1 - i) for i in range(tamanho))
        dv = (soma * 10) % 11 % 10
        if dv != int(d[tamanho]):
            return False
    return True


def _valor_cnpj(c: str) -> int:
    # CNPJ alfanumérico (Receita Federal, a partir de jul/2026): valor = ASCII - 48.
    return ord(c) - 48


def cnpj_valido(cnpj: str) -> bool:
    c = _alfanum(cnpj)
    if not re.fullmatch(r"[0-9A-Z]{12}[0-9]{2}", c) or _todos_iguais(c):
        return False
    pesos = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    for tamanho in (12, 13):
        p = pesos if tamanho == 12 else [6] + pesos
        soma = sum(_valor_cnpj(c[i]) * p[i] for i in range(tamanho))
        resto = soma % 11
        dv = 0 if resto < 2 else 11 - resto
        if dv != int(c[tamanho]):
            return False
    return True


def formatar_cpf(cpf: str) -> str:
    d = so_digitos(cpf)
    return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}" if len(d) == 11 else cpf


def formatar_cnpj(cnpj: str) -> str:
    c = _alfanum(cnpj)
    return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}" if len(c) == 14 else cnpj


MASCARA_CPF = "###.###.###-##"
MASCARA_CNPJ = "AA.AAA.AAA/AAAA-##"  # A = letra ou número (CNPJ alfanumérico)


def aplicar_mascara(valor: str | None, mascara: str) -> str:
    """Formata parcialmente conforme a máscara (# = dígito, A = letra/dígito), cortando o excesso.

    Mesma regra da máscara em JavaScript usada nos campos (ui/estilos.py).
    """
    alnum = "A" in mascara
    chars = _alfanum(valor) if alnum else so_digitos(valor)
    saida, i = [], 0
    for slot in mascara:
        if i >= len(chars):
            break
        if slot in "#A":
            while i < len(chars) and not (chars[i].isdigit() or (slot == "A" and chars[i].isalpha())):
                i += 1
            if i >= len(chars):
                break
            saida.append(chars[i])
            i += 1
        else:
            saida.append(slot)
    return re.sub(r"[^0-9A-Z]+$", "", "".join(saida))


def tipo_documento(valor: str | None) -> str | None:
    """"CPF" ou "CNPJ" pelo tamanho do valor, ou None se não der para saber."""
    c = _alfanum(valor)
    if len(c) == 11 and c.isdigit():
        return "CPF"
    if len(c) == 14:
        return "CNPJ"
    return None


def validar_documento(valor: str | None, aceita_cpf: bool = True, aceita_cnpj: bool = True) -> str:
    """Aceita CPF (11 dígitos) e/ou CNPJ (14 caracteres, numérico ou alfanumérico)."""
    bruto = (valor or "").strip()
    if not bruto:
        return ""
    c = _alfanum(bruto)
    if len(c) == 11 and c.isdigit() and aceita_cpf:
        if cpf_valido(c):
            return formatar_cpf(c)
        raise ValueError("CPF inválido: confira os dígitos.")
    if len(c) == 14 and aceita_cnpj:
        if cnpj_valido(c):
            return formatar_cnpj(c)
        raise ValueError("CNPJ inválido: confira os dígitos.")
    esperado = " ou ".join(
        n for n, ok in (("CPF (11 dígitos)", aceita_cpf), ("CNPJ (14 caracteres)", aceita_cnpj)) if ok
    )
    raise ValueError(f"Documento incompleto: informe um {esperado}.")


def chave_documento(valor: str | None) -> str:
    """Forma canônica para comparar documentos (sem pontuação, maiúsculo)."""
    return _alfanum(valor)


# ------------------------------------------------------------------- telefone

DDDS = frozenset(
    {11, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 24, 27, 28, 31, 32, 33, 34, 35, 37, 38,
     41, 42, 43, 44, 45, 46, 47, 48, 49, 51, 53, 54, 55, 61, 62, 63, 64, 65, 66, 67, 68,
     69, 71, 73, 74, 75, 77, 79, 81, 82, 83, 84, 85, 86, 87, 88, 89, 91, 92, 93, 94, 95,
     96, 97, 98, 99}
)


def _digitos_telefone(valor: str | None) -> str:
    """Dígitos com DDD, sem +55 e sem o 0 de interurbano."""
    d = so_digitos(valor)
    if len(d) in (12, 13) and d.startswith("55"):
        d = d[2:]
    if len(d) in (11, 12) and d.startswith("0"):
        d = d[1:]
    return d


def link_whatsapp(telefone: str | None) -> str | None:
    """Link wa.me para o telefone, ou None se não der para montar um número válido."""
    d = _digitos_telefone(telefone)
    if len(d) not in (10, 11) or int(d[:2]) not in DDDS:
        return None
    return f"https://wa.me/55{d}"


def validar_telefone(valor: str | None) -> str:
    bruto = (valor or "").strip()
    if not bruto:
        return ""
    d = _digitos_telefone(bruto)
    if len(d) not in (10, 11):
        raise ValueError("Telefone deve ter DDD + número, ex.: (87) 99900-1122.")
    if int(d[:2]) not in DDDS:
        raise ValueError(f"DDD {d[:2]} não existe.")
    numero = d[2:]
    if len(numero) == 9:
        if numero[0] != "9":
            raise ValueError("Celular com 9 dígitos deve começar com 9.")
        return f"({d[:2]}) {numero[:5]}-{numero[5:]}"
    if numero[0] not in "2345":
        raise ValueError("Número fixo inválido. Se for celular, falta o 9 na frente.")
    return f"({d[:2]}) {numero[:4]}-{numero[4:]}"


# --------------------------------------------------------------------- e-mail

_EMAIL_RE = re.compile(
    r"^[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}$"
)
_DOMINIOS_COMUNS = (
    "gmail.com", "hotmail.com", "outlook.com", "outlook.com.br", "live.com", "yahoo.com",
    "yahoo.com.br", "icloud.com", "uol.com.br", "bol.com.br", "terra.com.br", "msn.com",
)


def validar_email(valor: str | None) -> str:
    email = (valor or "").strip().lower()
    if not email:
        return ""
    local = email.split("@", 1)[0]
    if (
        not _EMAIL_RE.match(email)
        or len(email) > 254
        or len(local) > 64
        or ".." in email
        or local.startswith(".")
        or local.endswith(".")
    ):
        raise ValueError("E-mail inválido, ex.: nome@dominio.com.")
    return email


def sugerir_email(email: str | None) -> str | None:
    """Sugere correção para erros de digitação comuns (gmial.com, hotmal.com...)."""
    if not email or "@" not in email:
        return None
    local, dominio = email.rsplit("@", 1)
    if dominio in _DOMINIOS_COMUNS:
        return None
    parecido = difflib.get_close_matches(dominio, _DOMINIOS_COMUNS, n=1, cutoff=0.8)
    return f"{local}@{parecido[0]}" if parecido else None


# ------------------------------------------------------------------------ CEP


def validar_cep(valor: str | None) -> str:
    bruto = (valor or "").strip()
    if not bruto:
        return ""
    d = so_digitos(bruto)
    if len(d) != 8 or d == "00000000":
        raise ValueError("CEP deve ter 8 dígitos, ex.: 56903-000.")
    return f"{d[:5]}-{d[5:]}"


class CepIndisponivel(Exception):
    """Serviços de CEP fora do ar ou sem internet."""


_cache_cep: dict[str, dict[str, str] | None] = {}


def _via_cep(cep: str) -> dict[str, str] | None:
    r = requests.get(f"https://viacep.com.br/ws/{cep}/json/", timeout=4)
    if r.status_code == 400:
        return None
    r.raise_for_status()
    dados = r.json()
    if dados.get("erro"):
        return None
    return {
        "logradouro": dados.get("logradouro") or "",
        "bairro": dados.get("bairro") or "",
        "cidade": dados.get("localidade") or "",
        "estado": (dados.get("uf") or "").upper(),
    }


def _brasil_api(cep: str) -> dict[str, str] | None:
    r = requests.get(f"https://brasilapi.com.br/api/cep/v1/{cep}", timeout=4)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    dados = r.json()
    return {
        "logradouro": dados.get("street") or "",
        "bairro": dados.get("neighborhood") or "",
        "cidade": dados.get("city") or "",
        "estado": (dados.get("state") or "").upper(),
    }


def buscar_cep(valor: str) -> dict[str, str] | None:
    """Endereço do CEP (ViaCEP, com BrasilAPI de reserva).

    Devolve None se o CEP não existe; levanta CepIndisponivel se nenhum serviço respondeu.
    """
    cep = so_digitos(valor)
    if len(cep) != 8:
        return None
    if cep in _cache_cep:
        return _cache_cep[cep]
    for fonte in (_via_cep, _brasil_api):
        try:
            resultado = fonte(cep)
        except (requests.RequestException, ValueError):
            continue
        _cache_cep[cep] = resultado
        return resultado
    raise CepIndisponivel("Não foi possível consultar o CEP agora. Preencha o endereço à mão.")
