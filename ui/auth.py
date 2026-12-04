"""Login com Google (OIDC do Streamlit) e controle de acesso.

Regras:
- Sem a seção [auth] nos secrets, o app só abre se MODO_DESENVOLVIMENTO = true
  (uso local). Em produção isso nunca deve estar ligado.
- Só entram e-mails liberados em [acesso].emails. Itens começando com "@"
  liberam um domínio inteiro (ex.: "@ufape.edu.br").
- Usuário marcado como inativo na tabela `usuarios` é bloqueado.
"""
from __future__ import annotations

import logging

import streamlit as st

from db.connection import execute_returning
from ui import componentes as comp, estilos

log = logging.getLogger("selaria")

_USUARIO_DEV = {"email": "selaria@gmail.com", "name": "Modo desenvolvimento"}


def _secret(nome: str, padrao=None):
    try:
        return st.secrets.get(nome, padrao)
    except Exception:
        return padrao


def auth_configured() -> bool:
    auth = _secret("auth", {}) or {}
    return bool(auth.get("client_id") and auth.get("client_secret"))


def modo_desenvolvimento() -> bool:
    return bool(_secret("MODO_DESENVOLVIMENTO", False))


def _lista_acesso() -> list[str]:
    acesso = _secret("acesso", {}) or {}
    return [str(e).strip().lower() for e in acesso.get("emails", []) if str(e).strip()]


def email_autorizado(email: str, permitidos: list[str]) -> bool:
    email = (email or "").strip().lower()
    if not email or "@" not in email:
        return False
    dominio = "@" + email.split("@", 1)[1]
    return email in permitidos or dominio in permitidos


def _tela(titulo: str, texto: str) -> None:
    estilos.inject_styles()
    comp.page_header("Selaria Horizonte", "ERP de selaria e arreios para cavalo")
    st.subheader(titulo)
    st.write(texto)


def require_login() -> dict | None:
    if not auth_configured():
        if modo_desenvolvimento():
            st.session_state["user"] = _USUARIO_DEV
            return _USUARIO_DEV
        _tela(
            "Login não configurado",
            "O acesso exige login com Google. Configure a seção [auth] nos secrets "
            "(veja o README). Para testar localmente sem login, defina "
            "MODO_DESENVOLVIMENTO = true no secrets.toml local.",
        )
        return None

    if not st.user.is_logged_in:
        _tela("Entrar", "Use sua conta Google para acessar o sistema.")
        st.button("Entrar com Google", on_click=st.login, type="primary")
        return None

    email = (st.user.email or "").strip().lower()
    nome = getattr(st.user, "name", None) or email
    permitidos = _lista_acesso()
    if not email_autorizado(email, permitidos):
        log.warning("Acesso negado (fora da lista): %s", email)
        _tela(
            "Acesso não autorizado",
            f"A conta {email or '(sem e-mail)'} não tem permissão para usar este sistema. "
            "Peça ao administrador para liberar seu e-mail.",
        )
        st.button("Sair", on_click=st.logout)
        return None

    if not _registrar_acesso(email, nome, getattr(st.user, "sub", None)):
        log.warning("Acesso negado (usuário inativo): %s", email)
        _tela("Acesso bloqueado", f"O usuário {email} está desativado.")
        st.button("Sair", on_click=st.logout)
        return None

    user = {"email": email, "name": nome}
    st.session_state["user"] = user
    return user


def _registrar_acesso(email: str, nome: str, google_sub: str | None) -> bool:
    """Cria/atualiza o usuário e devolve se ele está ativo.

    O registro é feito uma vez por sessão; falha de banco não bloqueia quem
    já passou pela lista de acesso, mas fica no log.
    """
    chave = f"_acesso_registrado_{email}"
    if chave in st.session_state:
        return st.session_state[chave]
    try:
        row = execute_returning(
            """
            INSERT INTO usuarios (email, nome, google_sub)
            VALUES (%s, %s, %s)
            ON CONFLICT (email) DO UPDATE
              SET nome = EXCLUDED.nome,
                  google_sub = COALESCE(EXCLUDED.google_sub, usuarios.google_sub),
                  updated_at = NOW()
            RETURNING ativo
            """,
            (email, nome, google_sub),
        )
        ativo = bool(row and row["ativo"])
    except Exception:
        log.warning("Falha ao registrar usuário %s", email, exc_info=True)
        ativo = True
    st.session_state[chave] = ativo
    return ativo


def logout_button() -> None:
    if auth_configured() and st.user.is_logged_in:
        if st.sidebar.button("Sair"):
            st.logout()


def current_email() -> str:
    user = st.session_state.get("user") or {}
    return user.get("email", "dev@selaria.local")
