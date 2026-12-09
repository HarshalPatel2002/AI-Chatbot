"""LangSmith tracing for AUTHENTICATED users only.

Design
* Tracing is never switched on globally. Do not set LANGSMITH_TRACING=true: each chat turn is traced (or explicitly
  NOT traced) by run_with_tracing(), so a guest can never leak into LangSmith even if the variable is set.
* Each authenticated turn becomes one root run, "chat_turn", with clean inputs/outputs:
      inputs  -> {"user_input": "<what the user typed>"}
      outputs -> {"chatbot_output": "<the reply>", "route": ..., "sources": [...]}
  The LangGraph run (router, nodes, model calls) is nested underneath it.
* The root run carries metadata (user_email, conversation_id/thread_id, turn_id ...) and tags ("user:<email>"),
  so you can filter by user and see each conversation in LangSmith's Threads view.

This module imports langsmith lazily; without it the app still works (tracing is simply off).
"""
from __future__ import annotations

import os
import uuid
from dataclasses import asdict, dataclass, field
from typing import Callable

from core.log import get_logger
from core.text import content_to_text

log = get_logger(__name__)

_ENV_KEYS = ("LANGSMITH_API_KEY", "LANGSMITH_PROJECT", "LANGSMITH_ENDPOINT", "LANGSMITH_WORKSPACE_ID")
DEFAULT_PROJECT = "chatbot"
_warned_missing_langsmith = False


def _truthy(value, default: bool = True) -> bool:
    if value is None or str(value).strip() == "":
        return default
    return str(value).strip().lower() not in {"0", "false", "no", "off"}


def configure_langsmith(get_secret: Callable[[str], str]) -> bool:
    """Copy LangSmith settings from st.secrets into the environment (never LANGSMITH_TRACING).

    Returns True when user tracing is possible: an API key exists and LANGSMITH_TRACE_USERS is not false.
    """
    for key in _ENV_KEYS:
        if not os.environ.get(key):
            value = get_secret(key)
            if value:
                os.environ[key] = value
    if not os.environ.get("LANGSMITH_API_KEY"):
        return False
    return _truthy(get_secret("LANGSMITH_TRACE_USERS"), default=True)


@dataclass(frozen=True)
class TraceContext:
    user_email: str
    user_id: str
    conversation_id: str
    turn_id: str
    user_input: str
    project: str = DEFAULT_PROJECT
    attachment_types: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict | None) -> "TraceContext | None":
        if not data:
            return None
        try:
            return cls(**data)
        except TypeError:
            return None

    def metadata(self) -> dict:
        return {
            "user_email": self.user_email,
            "user_id": self.user_id,
            # LangSmith's Threads view groups runs by one of: thread_id / conversation_id / session_id.
            "thread_id": self.conversation_id,
            "conversation_id": self.conversation_id,
            "turn_id": self.turn_id,
            "authenticated": True,
            "app": "chatbot",
            "attachment_count": len(self.attachment_types),
            "attachment_types": list(self.attachment_types),
        }

    def tags(self) -> list[str]:
        return ["chatbot", "authenticated", f"user:{self.user_email}"]


def build_trace_context(
    user, conversation_id: str, user_input: str, attachments=(), get_secret: Callable[[str], str] | None = None
) -> TraceContext | None:
    """Return a TraceContext for a signed-in user, or None (= do not trace) for guests / unconfigured setups."""
    if not (isinstance(user, dict) and user.get("user_id") and user.get("email")):
        return None  # anonymous: never traced
    if not configure_langsmith(get_secret or (lambda key: os.environ.get(key, ""))):
        return None
    return TraceContext(
        user_email=str(user["email"]).strip().lower(),
        user_id=str(user["user_id"]),
        conversation_id=str(conversation_id),
        turn_id=uuid.uuid4().hex,
        user_input=user_input or "",
        project=os.environ.get("LANGSMITH_PROJECT") or DEFAULT_PROJECT,
        attachment_types=[str(a.get("ext") or a.get("type") or "file") for a in (attachments or [])],
    )


class OutputCollector:
    """Accumulates the chatbot's visible reply from LangGraph stream events (for the trace's outputs)."""

    _AI_TYPES = ("AIMessage", "AIMessageChunk")

    def __init__(self, ignore_nodes=()):
        self.ignore_nodes = {str(n).lower() for n in ignore_nodes}
        self.text_parts: list[str] = []
        self.route: str | None = None
        self.has_image = False
        self.sources: list[str] = []
        self.stopped = False

    def feed(self, mode: str, payload) -> None:
        if mode == "updates" and isinstance(payload, dict):
            for node, update in payload.items():
                if str(node).lower() in self.ignore_nodes and isinstance(update, dict) and update.get("route"):
                    self.route = str(update["route"])
            return
        if mode != "messages":
            return
        chunk, metadata = payload
        if str(((metadata or {}).get("langgraph_node")) or "").lower() in self.ignore_nodes:
            return
        if type(chunk).__name__ not in self._AI_TYPES:
            return
        kwargs = getattr(chunk, "additional_kwargs", None) or {}
        if kwargs.get("data_uri"):
            self.has_image = True  # never put base64 image data into a trace
            return
        for src in kwargs.get("sources") or []:
            url = src.get("url") if isinstance(src, dict) else None
            if isinstance(url, str) and url.startswith(("http://", "https://")) and url not in self.sources:
                self.sources.append(url)
        text = content_to_text(getattr(chunk, "content", ""))
        if text:
            self.text_parts.append(text)

    def result(self) -> dict:
        text = "".join(self.text_parts).strip()
        out = {"chatbot_output": text or ("[Generated image]" if self.has_image else "")}
        if self.route:
            out["route"] = self.route
        if self.sources:
            out["sources"] = self.sources
        if self.stopped:
            out["stopped"] = True
        return out


def _langsmith():
    global _warned_missing_langsmith
    try:
        import langsmith

        return langsmith
    except ImportError:
        if not _warned_missing_langsmith:
            _warned_missing_langsmith = True
            log.warning("langsmith is not installed; conversation tracing is disabled.")
        return None


def run_with_tracing(trace: TraceContext | None, work: Callable[[OutputCollector], None], ignore_nodes=()) -> OutputCollector:
    """Run `work(collector)`; trace it as one "chat_turn" run if `trace` is set, otherwise force tracing OFF.

    `work` must raise on failure (so the error is recorded on the run) and feed stream events to the collector.
    """
    collector = OutputCollector(ignore_nodes)
    ls = _langsmith()
    if ls is None:
        work(collector)
        return collector

    if trace is None:
        with ls.tracing_context(enabled=False):  # wins over a stray LANGSMITH_TRACING=true
            work(collector)
        return collector

    @ls.traceable(
        name="chat_turn",
        run_type="chain",
        project_name=trace.project,
        metadata=trace.metadata(),
        tags=trace.tags(),
    )
    def chat_turn(user_input: str) -> dict:
        work(collector)
        return collector.result()

    with ls.tracing_context(enabled=True):
        chat_turn(trace.user_input)
    return collector
