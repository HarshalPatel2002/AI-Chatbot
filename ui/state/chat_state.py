import uuid

import streamlit as st

from chat_storage.storage_service import delete_thread_from_disk, load_history, save_history
from ui.config.constants import THEMES


def is_guest() -> bool:
    user = st.session_state.get("user")
    return not (isinstance(user, dict) and user.get("user_id"))


def current_user_id() -> str:
    """Signed-in user id, or a random per-browser-session guest id (guests never share history)."""
    user = st.session_state.get("user")
    if isinstance(user, dict) and user.get("user_id"):
        return str(user["user_id"])
    if "guest_id" not in st.session_state:
        st.session_state["guest_id"] = f"guest_{uuid.uuid4().hex}"
    return st.session_state["guest_id"]


def generate_thread_id() -> str:
    return str(uuid.uuid4())


def activate_thread(thread_id: str):
    st.session_state["thread_id"] = thread_id
    st.session_state["message_history"] = st.session_state["thread_histories"].setdefault(thread_id, [])


def reset_chat():
    st.session_state["is_generating"] = False
    st.session_state["stop_requested"] = False
    st.session_state["pending"] = None
    activate_thread(generate_thread_id())


def _load_for_current_user():
    if is_guest():
        threads, titles, histories = [], {}, {}  # guest chats live only in this browser session
    else:
        threads, titles, histories = load_history(user_id=current_user_id())
    st.session_state["chat_threads"] = threads
    st.session_state["chat_titles"] = titles
    st.session_state["thread_histories"] = histories
    st.session_state["loaded_for_user"] = current_user_id()


def reload_user_history():
    _load_for_current_user()
    reset_chat()


def persist_history(thread_id: str | None = None):
    """Save titles/order for all threads and the message body of one thread (default: the active one)."""
    if is_guest():
        return
    save_history(
        st.session_state["chat_threads"],
        st.session_state["chat_titles"],
        st.session_state["thread_histories"],
        user_id=current_user_id(),
        only_thread=thread_id or st.session_state.get("thread_id"),
    )


def delete_thread(thread_id: str):
    uid = current_user_id()
    if not is_guest():
        delete_thread_from_disk(
            thread_id,
            st.session_state["chat_threads"],
            st.session_state["chat_titles"],
            st.session_state["thread_histories"],
            user_id=uid,
        )
    else:
        if thread_id in st.session_state["chat_threads"]:
            st.session_state["chat_threads"].remove(thread_id)
        st.session_state["chat_titles"].pop(thread_id, None)
        st.session_state["thread_histories"].pop(thread_id, None)

    from ui.services.chat_service import purge_thread  # lazy: keeps this module free of graph imports

    purge_thread(f"{uid}:{thread_id}")

    if st.session_state.get("thread_id") == thread_id:
        remaining = st.session_state["chat_threads"]
        activate_thread(remaining[-1]) if remaining else reset_chat()


def finish_turn(pending: dict, reply: dict):
    """Single exit point for a generation: record the reply, clear flags, save. Safe to call from `finally`."""
    st.session_state["is_generating"] = False
    st.session_state["stop_requested"] = False
    st.session_state["pending"] = None
    thread_id = pending["thread_id"]
    st.session_state["thread_histories"].setdefault(thread_id, []).append(reply)
    persist_history(thread_id)


def init_state():
    defaults = {
        "thread_histories": {},
        "chat_threads": [],
        "chat_titles": {},
        "is_generating": False,
        "stop_requested": False,
        "pending": None,
        "last_voice_id": None,
        "user": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    if "theme" not in st.session_state:
        requested = st.query_params.get("theme")
        st.session_state["theme"] = requested if requested in THEMES else "Default"

    if st.session_state.get("loaded_for_user") != current_user_id():
        _load_for_current_user()

    if "thread_id" not in st.session_state:
        st.session_state["thread_id"] = generate_thread_id()
    if "message_history" not in st.session_state:
        activate_thread(st.session_state["thread_id"])
