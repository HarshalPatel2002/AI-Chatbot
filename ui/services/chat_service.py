"""Runs the LangGraph chatbot and streams it into Streamlit placeholders.

The graph runs in a worker thread and the Streamlit script polls a queue. Polling matters: Streamlit only
interrupts a script when it touches the UI, so without it the Stop button could not interrupt a long node
(deep research, image generation) until that node finished.
"""
import queue
import threading
import time

import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage

from core.errors import user_facing_error
from core.log import get_logger
from main import chatbot
from ui.config.constants import ROUTER_NODE_NAMES, STAGES
from ui.utils.helpers import (
    content_to_text,
    extract_generated_files,
    extract_image_src,
    extract_sources,
    is_router_token,
    stage_html,
)

log = get_logger(__name__)
TICK_SECONDS = 0.5
STOPPED_NOTE = "*(Generation stopped)*"


def _empty_reply(content: str = "") -> dict:
    return {"role": "assistant", "type": "text", "content": content, "image_src": None, "files": [], "sources": []}


def error_reply(exc: BaseException) -> dict:
    return _empty_reply(f"⚠️ {user_facing_error(exc)}")


def interrupted_reply(progress: dict) -> dict:
    """Reply recorded when a run is cut short (Stop button, refresh, another widget click)."""
    text = (progress.get("text") or "").strip()
    reply = _empty_reply(f"{text}\n\n{STOPPED_NOTE}" if text else STOPPED_NOTE)
    reply["image_src"] = progress.get("image_src")
    reply["type"] = "image" if reply["image_src"] else "text"
    return reply


def heal_thread(config: dict) -> None:
    """If a previous run died after the user message was checkpointed, close the dangling turn."""
    try:
        values = chatbot.get_state(config).values or {}
        messages = values.get("messages") or []
        if messages and isinstance(messages[-1], HumanMessage):
            chatbot.update_state(
                config,
                {"messages": [AIMessage(content="(The previous reply was interrupted.)")]},
                as_node="text_to_text",
            )
    except Exception:
        log.warning("Could not repair thread state.", exc_info=True)


def purge_thread(scoped_thread_id: str) -> None:
    try:
        from main import delete_thread_checkpoints

        delete_thread_checkpoints(scoped_thread_id)
    except Exception:
        log.warning("Could not purge checkpoints.", exc_info=True)


def _worker(events: "queue.Queue", cancel: threading.Event, human_message, config) -> None:
    try:
        for item in chatbot.stream(
            {"messages": [human_message]}, config=config, stream_mode=["messages", "updates"]
        ):
            if cancel.is_set():
                break
            events.put(("event", item))
        events.put(("done", None))
    except BaseException as exc:  # forwarded to the Streamlit thread and re-raised there
        events.put(("error", exc))


def stream_reply(human_message, config, stage_placeholder, text_placeholder, progress=None):
    progress = progress if progress is not None else {}
    progress.update(text="", image_src=None)
    text_chunks: list[str] = []
    image_src = None
    files: list[dict] = []
    sources: list[dict] = []
    stage = None
    started = time.monotonic()

    def show_stage(key, force=False):
        nonlocal stage
        if key in STAGES and (key != stage or force):
            stage = key
            stage_placeholder.markdown(stage_html(key, int(time.monotonic() - started)), unsafe_allow_html=True)

    def handle(mode, payload):
        nonlocal image_src, sources, stage
        if mode == "updates" and isinstance(payload, dict):
            for node_name, update in payload.items():
                if str(node_name).lower() in ROUTER_NODE_NAMES and isinstance(update, dict):
                    route = str(update.get("route", "")).strip().lower()
                    if route in STAGES:
                        show_stage(route)
            return
        if mode != "messages":
            return

        chunk, metadata = payload
        inner = str(metadata.get("langgraph_node", "")).lower()
        if inner in ROUTER_NODE_NAMES:
            return
        if inner in STAGES:
            show_stage(inner)
        if not isinstance(chunk, AIMessage):
            return

        for f in extract_generated_files(chunk):
            if f not in files:
                files.append(f)
        chunk_sources = extract_sources(chunk)
        if chunk_sources:
            sources = chunk_sources

        src = extract_image_src(chunk)
        if src:
            image_src = src
            progress["image_src"] = src
            return

        text = content_to_text(chunk.content)
        if not text or (not text_chunks and is_router_token(text)):
            return
        if not text_chunks and stage == "text_to_text":
            stage_placeholder.empty()
            stage = None
        text_chunks.append(text)
        progress["text"] = "".join(text_chunks)
        text_placeholder.markdown(progress["text"] + "▌")

    show_stage("text_to_text")

    events: queue.Queue = queue.Queue()
    cancel = threading.Event()
    threading.Thread(target=_worker, args=(events, cancel, human_message, config), daemon=True).start()
    try:
        while True:
            try:
                kind, payload = events.get(timeout=TICK_SECONDS)
            except queue.Empty:
                # Touch the UI so Streamlit can interrupt us, and keep the elapsed-time label fresh.
                if stage:
                    show_stage(stage, force=True)
                elif text_chunks:
                    text_placeholder.markdown("".join(text_chunks) + "▌")
                if st.session_state.get("stop_requested"):
                    break
                continue
            if kind == "done":
                break
            if kind == "error":
                raise payload
            handle(*payload)
            if st.session_state.get("stop_requested"):
                break
    finally:
        cancel.set()

    full_text = "".join(text_chunks)
    if is_router_token(full_text):
        full_text = ""

    if not image_src and not files and not full_text.strip() and not st.session_state.get("stop_requested"):
        state = chatbot.get_state(config)
        for message in reversed(state.values.get("messages", [])):
            if isinstance(message, HumanMessage):
                break
            if isinstance(message, AIMessage):
                files.extend(extract_generated_files(message))
                msg_sources = extract_sources(message)
                if msg_sources:
                    sources = msg_sources
                src = extract_image_src(message)
                if src:
                    image_src = src
                    break
                text = content_to_text(message.content)
                if text.strip() and not is_router_token(text):
                    full_text = text
                    break

    if st.session_state.get("stop_requested"):
        full_text = f"{full_text}\n\n{STOPPED_NOTE}" if full_text else STOPPED_NOTE

    stage_placeholder.empty()
    text_placeholder.markdown(full_text) if full_text else text_placeholder.empty()

    return {
        "role": "assistant",
        "type": "image" if image_src else "text",
        "content": full_text,
        "image_src": image_src,
        "files": files,
        "sources": sources,
    }
