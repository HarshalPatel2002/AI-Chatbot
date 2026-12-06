import html

import streamlit as st

from chat_storage.storage_service import MIN_PASSWORD_LEN, authenticate_user, register_user
from ui.state.chat_state import reload_user_history


@st.dialog("Account Sign In")
def login_dialog():
    user = st.session_state.get("user")
    if user:
        st.markdown(f"Signed in as **{html.escape(str(user.get('email', 'user')))}**")
        if st.button("Log out", key="logout_btn"):
            st.session_state["user"] = None
            reload_user_history()
            st.rerun()
        return

    tab_login, tab_register = st.tabs(["Sign In", "Create Account"])

    with tab_login:
        email = st.text_input("Email", key="login_email", placeholder="you@example.com")
        password = st.text_input("Password", key="login_password", type="password")
        if st.button("Sign in", key="login_submit", type="primary"):
            ok, res = authenticate_user(email, password)
            if ok:
                st.session_state["user"] = res
                reload_user_history()
                st.rerun()
            else:
                st.error(str(res))

    with tab_register:
        reg_email = st.text_input("Email", key="reg_email", placeholder="you@example.com")
        reg_pass = st.text_input(f"Password (min {MIN_PASSWORD_LEN} chars)", key="reg_password", type="password")
        if st.button("Create Account", key="reg_submit", type="primary"):
            ok, res = register_user(reg_email, reg_pass)
            if ok:
                st.session_state["user"] = {"user_id": res, "email": reg_email.strip().lower()}
                reload_user_history()
                st.rerun()
            else:
                st.error(str(res))
