# import sqlite3
# from typing import Literal

# from langchain_core.runnables import RunnableConfig
# from langgraph.checkpoint.sqlite import SqliteSaver
# from langgraph.graph import END, START, StateGraph
# from pydantic import BaseModel, Field

# from core.log import get_logger
# from core.paths import data_dir
# from core.routing import DEFAULT_ROUTE, parse_route, route_to_graph
# from core.text import message_text
# from models import get_text_model
# from state import State
# from subgraph.deep_research import text_to_deep_research
# from subgraph.text_to_img import text_to_img
# from subgraph.text_to_text import Text_to_text
# from subgraph.websearch import text_to_websearch

# log = get_logger(__name__)

# ROUTER_CONTEXT_CHARS = 1500
# DB_PATH = data_dir() / "langgraph_checkpoints.db"


# class RouteDecision(BaseModel):
#     route: Literal["normal", "text_to_text", "text_to_image", "web_search", "deep_research"] = Field(
#         description="The best execution pipeline for the user's request."
#     )
#     refined_query: str = Field(
#         default="",
#         description="Standalone, context-resolved query for web_search/deep_research, or detailed visual prompt for text_to_image.",
#     )


# def _recent_context(messages, limit: int = 4) -> str:
#     snippets = []
#     for msg in messages[-limit:-1]:
#         txt = message_text(getattr(msg, "content", ""))[:220]
#         if txt:
#             snippets.append(f"{getattr(msg, 'type', 'user')}: {txt}")
#     return "\n".join(snippets)


# def router(state: State, config: RunnableConfig):
#     messages = state.get("messages", [])
#     last_message = messages[-1]
#     full_text = message_text(getattr(last_message, "content", last_message))

#     configurable = (config or {}).get("configurable") or {}
#     has_images = bool(configurable.get("image_data_uris"))
#     additional_kwargs = getattr(last_message, "additional_kwargs", {}) or {}
#     has_attachments = bool(additional_kwargs.get("attachments")) or "[Attached File:" in full_text or has_images
#     text = full_text[:ROUTER_CONTEXT_CHARS]

#     attachment_rule = ""
#     if has_attachments:
#         attachment_rule = (
#             "\nAttachment rule:\n- The user attached image(s) or document(s). Unless they explicitly ask to "
#             "generate/draw a NEW image or explicitly ask to search the live web, choose `text_to_text`.\n"
#         )

#     prompt = f"""You are an intelligent request router for a multimodal AI assistant.

# Recent conversation context:
# {_recent_context(messages) or "(New conversation)"}

# Current user request:
# {text}

# Categories:
# - normal: Casual conversation, greetings, simple general knowledge.
# - text_to_text: Coding, math, writing, summarization, translation, or analyzing attached documents/images.
# - text_to_image: User explicitly wants to generate, draw, create, or render an image.
# - web_search: Needs real-time/current information, news, live prices, weather, or explicit web lookup.
# - deep_research: Multi-source investigation, comprehensive market/technical comparison, or deep analysis.
# {attachment_rule}
# Also populate `refined_query` with a clean standalone query (resolving pronouns like "it" or "that" using recent conversation context)."""

#     model = get_text_model()  # configuration errors must surface to the user, not be swallowed below
#     route, refined_query = DEFAULT_ROUTE, text
#     try:
#         decision = model.with_structured_output(RouteDecision).invoke(prompt)
#         route = parse_route(decision.route)
#         if decision.refined_query and decision.refined_query.strip():
#             refined_query = decision.refined_query.strip()
#     except Exception as exc:
#         log.warning("Structured routing failed (%s); trying plain-text routing.", type(exc).__name__)
#         try:
#             response = model.invoke(prompt + "\nReturn ONLY the category name.")
#             route = parse_route(message_text(response.content))
#         except Exception:
#             log.exception("Routing failed; defaulting to %s.", DEFAULT_ROUTE)

#     if has_attachments and route not in ("text_to_image", "web_search"):
#         route = "text_to_text"
#     return {"route": route, "refined_query": refined_query}


# graph = StateGraph(State)
# graph.add_node("router", router)
# graph.add_node("text_to_text", Text_to_text)
# graph.add_node("text_to_image", text_to_img)
# graph.add_node("web_search", text_to_websearch)
# graph.add_node("deep_research", text_to_deep_research)

# graph.add_edge(START, "router")
# graph.add_conditional_edges(
#     "router",
#     route_to_graph,
#     {name: name for name in ("text_to_text", "text_to_image", "web_search", "deep_research")},
# )
# for node in ("text_to_text", "text_to_image", "web_search", "deep_research"):
#     graph.add_edge(node, END)

# _conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
# _conn.execute("PRAGMA journal_mode=WAL;")
# checkpointer = SqliteSaver(_conn)

# chatbot = graph.compile(checkpointer=checkpointer)


# def delete_thread_checkpoints(thread_id: str) -> None:
#     """Remove every checkpoint for a conversation so deleted chats do not linger in the LangGraph DB."""
#     try:
#         checkpointer.delete_thread(thread_id)
#         return
#     except Exception as exc:  # older saver versions, or a transient error: fall back to SQL
#         log.info("checkpointer.delete_thread unavailable (%s); using SQL fallback.", type(exc).__name__)
#     try:
#         with _conn:
#             for table in ("checkpoints", "writes"):
#                 _conn.execute(f"DELETE FROM {table} WHERE thread_id = ?", (thread_id,))
#     except Exception:
#         log.exception("Could not purge checkpoints for a deleted thread.")


import sqlite3
from typing import Literal

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from core.log import get_logger
from core.paths import data_dir
from core.routing import DEFAULT_ROUTE, ROUTES, parse_route, route_to_graph
from core.text import message_text
from models import get_text_model
from state import State
from subgraph.deep_research import text_to_deep_research
from subgraph.doc_to_text import doc_to_text
from subgraph.img_to_text import img_to_text
from subgraph.text_to_img import text_to_img
from subgraph.text_to_text import Text_to_text
from subgraph.websearch import text_to_websearch

log = get_logger(__name__)

ROUTER_CONTEXT_CHARS = 1500
DB_PATH = data_dir() / "langgraph_checkpoints.db"

# Every pipeline in one place. The keys MUST equal core/routing.py::ROUTES (checked below).
PIPELINES = {
    "text_to_text": Text_to_text,
    "text_to_image": text_to_img,
    "web_search": text_to_websearch,
    "deep_research": text_to_deep_research,
    "img_to_text": img_to_text,
    "doc_to_text": doc_to_text,
}
if set(PIPELINES) != set(ROUTES):
    raise RuntimeError(f"main.PIPELINES and core.routing.ROUTES differ: {set(PIPELINES) ^ set(ROUTES)}")


class RouteDecision(BaseModel):
    route: Literal[
        "normal", "text_to_text", "text_to_image", "web_search", "deep_research", "img_to_text", "doc_to_text"
    ] = Field(description="The best execution pipeline for the user's request.")
    refined_query: str = Field(
        default="",
        description="Standalone, context-resolved query for web_search/deep_research, or detailed visual prompt for text_to_image.",
    )


def _recent_context(messages, limit: int = 4) -> str:
    snippets = []
    for msg in messages[-limit:-1]:
        txt = message_text(getattr(msg, "content", ""))[:220]
        if txt:
            snippets.append(f"{getattr(msg, 'type', 'user')}: {txt}")
    return "\n".join(snippets)


def router(state: State):
    messages = state.get("messages", [])
    last_message = messages[-1]
    full_text = message_text(getattr(last_message, "content", last_message))

    # Attachments for THIS turn arrive in the graph state (state["images"], state["docs"]).
    has_images = bool(state.get("images"))
    has_docs = bool(state.get("docs"))
    additional_kwargs = getattr(last_message, "additional_kwargs", {}) or {}
    has_attachments = has_images or has_docs or bool(additional_kwargs.get("attachments")) or "[Attached File:" in full_text
    text = full_text[:ROUTER_CONTEXT_CHARS]

    attachment_rule = ""
    if has_attachments:
        attachment_rule = (
            "\nAttachment rule:\n"
            "- The user attached "
            + ("image(s)" if has_images else "")
            + (" and " if has_images and has_docs else "")
            + ("document(s)" if has_docs else "file(s)")
            + ". Choose `img_to_text` for attached images and `doc_to_text` for attached documents, unless they "
            "explicitly ask to generate a NEW image (`text_to_image`) or to search the live web (`web_search`).\n"
        )

    prompt = f"""You are an intelligent request router for a multimodal AI assistant.

Recent conversation context:
{_recent_context(messages) or "(New conversation)"}

Current user request:
{text}

Categories:
- normal: Casual conversation, greetings, simple general knowledge.
- text_to_text: Coding, math, writing, summarization, translation.
- text_to_image: User explicitly wants to generate, draw, create, or render an image.
- web_search: Needs real-time/current information, news, live prices, weather, or explicit web lookup.
- deep_research: Multi-source investigation, comprehensive market/technical comparison, or deep analysis.
- img_to_text: The user attached image(s) and wants them summarised, described, read (OCR) or analysed.
- doc_to_text: The user attached a document (PDF, DOCX, text) and wants it summarised, queried or extracted.
{attachment_rule}
Also populate `refined_query` with a clean standalone query (resolving pronouns like "it" or "that" using recent conversation context)."""

    model = get_text_model()  # configuration errors must surface to the user, not be swallowed below
    route, refined_query = DEFAULT_ROUTE, text
    try:
        decision = model.with_structured_output(RouteDecision).invoke(prompt)
        route = parse_route(decision.route)
        if decision.refined_query and decision.refined_query.strip():
            refined_query = decision.refined_query.strip()
    except Exception as exc:
        log.warning("Structured routing failed (%s); trying plain-text routing.", type(exc).__name__)
        try:
            response = model.invoke(prompt + "\nReturn ONLY the category name.")
            route = parse_route(message_text(response.content))
        except Exception:
            log.exception("Routing failed; defaulting to %s.", DEFAULT_ROUTE)

    # Deterministic guard rails (never trust the LLM alone for attachments):
    if has_images or has_docs:
        if route not in ("text_to_image", "web_search"):
            route = "img_to_text" if has_images else "doc_to_text"  # images win if both are attached
    elif route in ("img_to_text", "doc_to_text"):
        route = "text_to_text"  # nothing attached this turn: answer from the conversation instead
    elif has_attachments and route not in ("text_to_image", "web_search"):
        route = "text_to_text"
    return {"route": route, "refined_query": refined_query}


def clear_attachments(state: State):
    """Attachments belong to one turn. Clearing them stops stale images/docs leaking into the next message."""
    return {"images": [], "docs": []}


graph = StateGraph(State)
graph.add_node("router", router)
graph.add_node("clear_attachments", clear_attachments)
for name, pipeline in PIPELINES.items():
    graph.add_node(name, pipeline)
    graph.add_edge(name, "clear_attachments")
graph.add_edge("clear_attachments", END)

graph.add_edge(START, "router")
graph.add_conditional_edges("router", route_to_graph, {name: name for name in ROUTES})

_conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
_conn.execute("PRAGMA journal_mode=WAL;")
checkpointer = SqliteSaver(_conn)

chatbot = graph.compile(checkpointer=checkpointer)


def delete_thread_checkpoints(thread_id: str) -> None:
    """Remove every checkpoint for a conversation so deleted chats do not linger in the LangGraph DB."""
    try:
        checkpointer.delete_thread(thread_id)
        return
    except Exception as exc:  # older saver versions, or a transient error: fall back to SQL
        log.info("checkpointer.delete_thread unavailable (%s); using SQL fallback.", type(exc).__name__)
    try:
        with _conn:
            for table in ("checkpoints", "writes"):
                _conn.execute(f"DELETE FROM {table} WHERE thread_id = ?", (thread_id,))
    except Exception:
        log.exception("Could not purge checkpoints for a deleted thread.")