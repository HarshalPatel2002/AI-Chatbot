import streamlit as st

from core.secrets import get_secret
from core.tracing import build_trace_context

from ui.config.constants import DEFAULT_FILE_PROMPT
from ui.services.file_service import build_message_parts, process_uploads
from ui.state.chat_state import persist_history
from ui.utils.helpers import clean_title


def queue_message(text, upload_files, warnings):
    attachments, doc_blocks, image_uris, doc_files, file_warnings = process_uploads(upload_files)
    warnings = list(warnings) + file_warnings
    clean_msg = text.strip()

    if not clean_msg and not attachments:
        for w in warnings:
            st.toast(w, icon="⚠️")
        return

    prompt_text = clean_msg or DEFAULT_FILE_PROMPT
    content, kwargs = build_message_parts(prompt_text, [], attachments)

    thread_id = st.session_state["thread_id"]
    if thread_id not in st.session_state["chat_threads"]:
        st.session_state["chat_threads"].append(thread_id)
    if thread_id not in st.session_state["chat_titles"]:
        fallback = attachments[0]["name"] if attachments else "Voice question"
        st.session_state["chat_titles"][thread_id] = clean_title(clean_msg or fallback)

    st.session_state["message_history"].append(
        {"role": "user", "type": "text", "content": clean_msg, "attachments": list(attachments)}
    )
    persist_history(thread_id)

    # Snapshot the authenticated identity NOW, so the reply is always traced under the user who sent the message.
    # Guests get trace=None and are never sent to LangSmith.
    trace = build_trace_context(st.session_state.get("user"), thread_id, prompt_text, attachments, get_secret)

    st.session_state["pending"] = {
        "thread_id": thread_id,
        "content": content,
        "kwargs": kwargs,
        "images": image_uris,      
        "docs": doc_files,
        "warnings": warnings,
        "trace": trace.to_dict() if trace else None,
        }
    st.session_state["stop_requested"] = False
    st.session_state["is_generating"] = True
    st.rerun()
