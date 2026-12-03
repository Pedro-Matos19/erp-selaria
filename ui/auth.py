from __future__ import annotations

import logging

import streamlit as st

from db.connection import execute_returning, query_df
from ui import componentes as comp, estilos


def auth_configured() -> bool:
    try:
        auth = st.secrets.get("auth", {})
        return bool(auth.get("client_id") and auth.get("client_secret"))
    except Exception:
        return False


def require_login() -> dict | None:
    if not auth_configured():
        user = {
            "email": "selaria@gmail.com",
        }
        st.session_state["user"] = user
        return user

    if not st.user.is_logged_in:
        estilos.inject_styles()
        comp.page_header(
            "Selaria Horizonte",
            "ERP de selaria e arreios para cavalo — entre com Google para continuar.",
        )
        st.button("Entrar com Google", on_click=st.login, type="primary")
        return None

    email = st.user.email or "usuario@google.com"
    nome = getattr(st.user, "name", None) or email
    _upsert_usuario(email, nome, getattr(st.user, "sub", None))
    user = {"email": email, "name": nome}
    st.session_state["user"] = user
    return user


def _upsert_usuario(email: str, nome: str, google_sub: str | None) -> None:
    try:
        existing = query_df("SELECT id FROM usuarios WHERE email = %s", (email,))
        if existing.empty:
            execute_returning(
                """
                INSERT INTO usuarios (email, nome, google_sub)
                VALUES (%s, %s, %s)
                ON CONFLICT (email) DO UPDATE
                  SET nome = EXCLUDED.nome,
                      google_sub = COALESCE(EXCLUDED.google_sub, usuarios.google_sub),
                      updated_at = NOW()
                RETURNING id
                """,
                (email, nome, google_sub),
            )
        else:
            execute_returning(
                """
                UPDATE usuarios SET nome = %s, updated_at = NOW()
                WHERE email = %s RETURNING id
                """,
                (nome, email),
            )
    except Exception:
        # Não impede o acesso, mas registra para não sumir em silêncio.
        logging.getLogger("selaria").warning("Falha ao registrar usuário %s", email, exc_info=True)


def logout_button() -> None:
    if auth_configured() and st.user.is_logged_in:
        if st.sidebar.button("Sair"):
            st.logout()


def current_email() -> str:
    user = st.session_state.get("user") or {}
    return user.get("email", "dev@selaria.local")
