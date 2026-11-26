"""Autenticação Google via Streamlit Auth (OIDC)."""

from __future__ import annotations

import streamlit as st

from db.connection import execute_returning, query_df


def auth_configured() -> bool:
    try:
        auth = st.secrets.get("auth", {})
        return bool(auth.get("client_id") and auth.get("client_secret"))
    except Exception:
        return False


def require_login() -> dict | None:
    """
    Retorna dict do usuário autenticado ou None.
    Em modo local sem secrets de auth, permite acesso de desenvolvimento.
    """
    if not auth_configured():
        st.sidebar.warning(
            "Auth Google não configurada — modo desenvolvimento ativo. "
            "Configure `[auth]` em secrets.toml para produção."
        )
        user = {
            "email": "dev@selaria.local",
            "name": "Desenvolvedor Local",
        }
        st.session_state["user"] = user
        return user

    if not st.user.is_logged_in:
        st.title("Selaria Horizonte")
        st.caption("ERP de selaria e arreios para cavalo")
        st.info("Faça login com sua conta Google para acessar o sistema.")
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
        # Não bloqueia o uso se a tabela ainda não existir
        pass


def logout_button() -> None:
    if auth_configured() and st.user.is_logged_in:
        if st.sidebar.button("Sair"):
            st.logout()


def current_email() -> str:
    user = st.session_state.get("user") or {}
    return user.get("email", "dev@selaria.local")
