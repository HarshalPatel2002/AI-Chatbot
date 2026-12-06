import streamlit as st

from ui.components.login import login_dialog
from ui.config.constants import THEMES
from ui.state.chat_state import activate_thread, delete_thread, is_guest, reset_chat


def _on_theme_change():
    """Runs before the script body, so the new theme is applied in the same run (no extra st.rerun)."""
    choice = st.session_state.get("theme_selector")
    if choice in THEMES:
        st.session_state["theme"] = choice
        st.query_params["theme"] = choice


def render_sidebar():
    generating = st.session_state["is_generating"]

    st.sidebar.markdown(
        """
        <div class="sidebar-brand">
            <div class="brand-core"></div>
            <div>
                <div class="brand-text-title">Chatbot</div>
                <div class="brand-text-sub">Multimodal AI</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if generating:
        # Clicking any widget interrupts the running script; the interrupted turn is saved as "(Generation stopped)".
        st.sidebar.button("⏹ Stop generating", key="stop_btn", use_container_width=True)
    else:
        st.sidebar.button("+ New Conversation", key="new_chat", on_click=reset_chat)

    st.sidebar.markdown("<div class='sidebar-section-label'>Appearance</div>", unsafe_allow_html=True)
    st.sidebar.radio(
        "Theme",
        options=list(THEMES),
        index=list(THEMES).index(st.session_state.get("theme", "Default")),
        key="theme_selector",
        horizontal=True,
        label_visibility="collapsed",
        disabled=generating,
        on_change=_on_theme_change,
    )

    st.sidebar.markdown("<div class='sidebar-section-label'>Conversation History</div>", unsafe_allow_html=True)
    if is_guest():
        st.sidebar.markdown(
            "<div class='sidebar-note'>Guest mode: chats are kept only until you close this tab. "
            "Sign in to save them.</div>",
            unsafe_allow_html=True,
        )

    for thread_id in reversed(st.session_state["chat_threads"]):
        title = st.session_state["chat_titles"].get(thread_id, "New Chat")
        prefix = "🔹 " if thread_id == st.session_state["thread_id"] else "💬 "
        col_thread, col_del = st.sidebar.columns([0.82, 0.18], gap="small")
        with col_thread:
            st.button(f"{prefix}{title}", key=f"thread_{thread_id}", on_click=activate_thread, args=(thread_id,), disabled=generating)
        with col_del:
            st.button(
                "",
                icon=":material/delete:",
                key=f"del_{thread_id}",
                help="Delete conversation",
                on_click=delete_thread,
                args=(thread_id,),
                disabled=generating,
            )

    user = st.session_state.get("user")
    login_label = f"👤 {user['email']}" if user else "🔐 Sign In / Save chats"
    with st.sidebar.container(key="login_dock"):
        if st.button(login_label, key="login_btn", disabled=generating):
            login_dialog()
