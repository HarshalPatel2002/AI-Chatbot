import streamlit as st
from langchain_core.messages import HumanMessage

import os

# os.environ["LANGSMITH_TRACING"] = st.secrets["LANGSMITH_TRACING"]
import os
import streamlit as st

for key in ("LANGSMITH_TRACING", "LANGSMITH_API_KEY", "LANGSMITH_PROJECT", "LANGSMITH_ENDPOINT"):
    val = st.secrets.get(key) or os.getenv(key)
    if val is not None:
        os.environ[key] = str(val).lower() if isinstance(val, bool) else str(val)
os.environ["LANGSMITH_API_KEY"] = st.secrets["LANGSMITH_API_KEY"]
os.environ["LANGSMITH_PROJECT"] = st.secrets["LANGSMITH_PROJECT"]
os.environ["LANGSMITH_ENDPOINT"] = st.secrets["LANGSMITH_ENDPOINT"]

st.set_page_config(
    page_title="AI Chatbot",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded",
)

from core.log import get_logger
from core.tracing import TraceContext
from ui.components.chat_display import render_assistant_message, render_user_message, render_welcome
from ui.components.sidebar import render_sidebar
from ui.components.voice_input import voice_mic
from ui.config.constants import ACCEPTED_FILE_TYPES, AI_TAG_HTML
from ui.services.chat_service import error_reply, heal_thread, interrupted_reply, stream_reply
from ui.services.message_service import queue_message
from ui.state.chat_state import current_user_id, finish_turn, init_state
from ui.styles.custom_css import inject_custom_css
from ui.styles.themes import THEME_TOKENS, voice_tokens
from ui.utils.helpers import parse_submission

log = get_logger("app")

init_state()
theme = st.session_state.get("theme", "Default")
inject_custom_css(theme)
render_sidebar()

voice_value = voice_mic(
    disabled=st.session_state["is_generating"],
    theme=theme,
    tokens=voice_tokens(theme),
    key="voice_mic",
    default=None,
)

if st.session_state["message_history"]:
    for idx, msg in enumerate(st.session_state["message_history"]):
        if msg["role"] == "user":
            render_user_message(msg)
        else:
            render_assistant_message(msg, key=f"dl_{st.session_state['thread_id']}_{idx}")
else:
    render_welcome()

user_input = st.chat_input(
    "Thinking..." if st.session_state["is_generating"] else "Ask anything...",
    key="main_chat_input",
    accept_file="multiple",
    file_type=ACCEPTED_FILE_TYPES,
    disabled=st.session_state["is_generating"],
)

if user_input:
    text, files = parse_submission(user_input)
    if text or files:
        queue_message(text, files, [])

# A voice result that arrives mid-generation is left unconsumed and picked up on the next run.
if isinstance(voice_value, dict) and voice_value.get("id") and not st.session_state["is_generating"]:
    if voice_value["id"] != st.session_state["last_voice_id"]:
        st.session_state["last_voice_id"] = voice_value["id"]
        spoken_text = (voice_value.get("text") or "").strip()
        if spoken_text:
            queue_message(spoken_text, [], [])

if st.session_state["is_generating"]:
    pending = st.session_state.get("pending")
    if not pending:
        st.session_state["is_generating"] = False
        st.rerun()

    for w in pending["warnings"]:
        st.toast(w, icon="⚠️")

    config = {
        "configurable": {
            "thread_id": f"{current_user_id()}:{pending['thread_id']}",
           
        }
    }
    human_msg = HumanMessage(content=pending["content"], additional_kwargs=pending["kwargs"])
    graph_input = {  
        "messages": [human_msg],
        "images": pending.get("images") or [],
        "docs": pending.get("docs") or [],
    }
    progress: dict = {}
    reply = None

    with st.chat_message("assistant", avatar="🤖"):
        st.markdown(AI_TAG_HTML, unsafe_allow_html=True)
        stage_ph = st.empty()
        text_ph = st.empty()
        try:
            heal_thread(config)
            reply = stream_reply(
                graph_input, config, stage_ph, text_ph, progress, trace=TraceContext.from_dict(pending.get("trace"))  # <-- UPDATED HERE
            )
        except Exception as exc:
            log.exception("Generation failed")
            stage_ph.empty()
            reply = error_reply(exc)
        finally:
            # Runs on success, on error, AND when Streamlit interrupts the script (Stop button, refresh, widget click).
            finish_turn(pending, reply if reply is not None else interrupted_reply(progress))

    st.rerun()
