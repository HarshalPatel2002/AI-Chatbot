"""Pure routing helpers (no LangChain imports, so they are unit-testable)."""
import re

ROUTES = ("text_to_text", "text_to_image", "web_search", "deep_research", "img_to_text", "doc_to_text")
DEFAULT_ROUTE = "text_to_text"
_ALIASES = {"normal": "text_to_text"}
_ROUTE_RE = re.compile(r"text_to_image|text_to_text|web_search|deep_research|normal")


def normalize_route(route) -> str:
    route = _ALIASES.get(str(route or "").strip().lower(), str(route or "").strip().lower())
    return route if route in ROUTES else DEFAULT_ROUTE


def parse_route(raw: str) -> str:
    match = _ROUTE_RE.search((raw or "").strip().lower())
    return normalize_route(match.group(0)) if match else DEFAULT_ROUTE


def route_to_graph(state) -> str:
    return normalize_route(state.get("route", DEFAULT_ROUTE))
