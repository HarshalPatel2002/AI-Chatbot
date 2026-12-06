"""Pure text/message helpers shared by the graph and the UI (no Streamlit or LangChain imports)."""
import os
import re

MAX_HISTORY_CHARS = int(os.getenv("MAX_HISTORY_CHARS", "120000"))
_IMAGE_NOTES_RE = re.compile(r"\n*\s*IMAGE_NOTES:\s*(.+?)\s*\Z", re.IGNORECASE | re.DOTALL)


def content_to_text(content, sep: str = "") -> str:
    """Flatten str / multimodal-list content to text. Use sep="" for streamed token chunks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict):
                parts.append(part.get("text", "") if part.get("type", "text") == "text" else "")
        return sep.join(p for p in parts if p)
    return ""


def message_text(content) -> str:
    """Like content_to_text but newline-joined, with a marker when an image is attached (used for routing)."""
    text = content_to_text(content, sep="\n")
    if isinstance(content, list) and any(
        isinstance(p, dict) and p.get("type") in ("image_url", "image") for p in content
    ):
        text += "\n[The user attached an image.]"
    return text


def latest_question(state) -> str:
    refined = (state.get("refined_query") or "").strip()
    if refined:
        return refined
    messages = state.get("messages") or []
    if not messages:
        return ""
    content = getattr(messages[-1], "content", messages[-1])
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        return content_to_text(content, sep=" ").strip()
    return str(content).strip()


def split_image_notes(raw: str) -> tuple[str, str]:
    """Split a vision-model reply into (answer, notes). Notes are a hidden description kept for follow-up turns."""
    raw = raw or ""
    match = _IMAGE_NOTES_RE.search(raw)
    if not match:
        return raw.strip(), ""
    return raw[: match.start()].strip(), match.group(1).strip()


def trim_history(messages, max_chars: int | None = None) -> list:
    """Keep the most recent messages that fit the budget; always keep the last one; start on a human turn."""
    budget = MAX_HISTORY_CHARS if max_chars is None else max_chars
    kept, total = [], 0
    for msg in reversed(list(messages)):
        size = len(content_to_text(getattr(msg, "content", ""), sep="\n"))
        if kept and total + size > budget:
            break
        kept.append(msg)
        total += size
    kept.reverse()
    while len(kept) > 1 and getattr(kept[0], "type", "") != "human":
        kept.pop(0)
    return kept


def build_model_history(messages, max_chars: int | None = None) -> list:
    """Trim history and re-attach image notes to the assistant turns that analysed images."""
    out = []
    for msg in trim_history(messages, max_chars):
        notes = (getattr(msg, "additional_kwargs", None) or {}).get("image_notes")
        content = getattr(msg, "content", None)
        if notes and getattr(msg, "type", "") == "ai" and isinstance(content, str) and hasattr(msg, "model_copy"):
            msg = msg.model_copy(update={"content": f"{content}\n\n[Notes on the image(s) the user shared: {notes}]"})
        out.append(msg)
    return out
