import base64
import html
import io
import mimetypes
import re
from urllib.parse import urlparse

from core.text import content_to_text  # noqa: F401  (re-exported for the UI layer)
from ui.config.constants import ROUTE_TOKENS, STAGES


def format_size(num_bytes: int) -> str:
    if num_bytes < 1024 * 1024:
        return f"{max(num_bytes / 1024, 0.1):.1f} KB"
    return f"{num_bytes / (1024 * 1024):.1f} MB"


def file_ext(name: str) -> str:
    return name.rsplit(".", 1)[-1].lower() if "." in name else ""


def to_data_uri(data: bytes, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"


def decode_data_uri(src):
    if not isinstance(src, str):
        return None, None
    match = re.match(r"data:([\w/+.\-]+);base64,(.+)", src, re.DOTALL)
    if not match:
        return None, None
    try:
        return base64.b64decode(re.sub(r"\s+", "", match.group(2))), match.group(1)
    except Exception:
        return None, None


def extract_pdf(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted and int(reader.decrypt("")) == 0:
        raise ValueError("the PDF is password-protected")
    pages = []
    for number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(f"--- Page {number} ---\n{text}")
    return "\n\n".join(pages)


def extract_docx(data: bytes) -> str:
    from docx import Document

    document = Document(io.BytesIO(data))
    return "\n".join(p.text.strip() for p in document.paragraphs if p.text.strip())


def extract_text(ext: str, data: bytes) -> str:
    if ext == "pdf":
        return extract_pdf(data)
    if ext == "docx":
        return extract_docx(data)
    return data.decode("utf-8-sig", errors="replace")


def parse_submission(value):
    if isinstance(value, str):
        return value.strip(), []
    text = getattr(value, "text", None)
    files = getattr(value, "files", None)
    if isinstance(value, dict):
        text = value.get("text") if text is None else text
        files = value.get("files") if files is None else files
    return (text or "").strip(), list(files or [])


def clean_title(text: str) -> str:
    title = re.sub(r"[*_`$\[\]#>]", "", text.replace("\n", " ")).strip()
    return (title[:24] + "...") if len(title) > 24 else (title or "New Chat")


def normalize_generated_file(obj):
    if not isinstance(obj, dict):
        return None
    name = obj.get("name") or obj.get("file_name") or "generated-file"
    raw = obj.get("data") or obj.get("bytes")
    if raw is None:
        return None
    if isinstance(raw, (bytes, bytearray)):
        data = bytes(raw)
    elif isinstance(raw, str):
        decoded, _ = decode_data_uri(raw)
        data = decoded if decoded is not None else raw.encode("utf-8")
    else:
        return None
    mime = obj.get("mime") or mimetypes.guess_type(name)[0] or "application/octet-stream"
    return {"name": name, "mime": mime, "bytes": data}


def extract_generated_files(message) -> list[dict]:
    raw = message.additional_kwargs.get("generated_file") or message.additional_kwargs.get("generated_files")
    if raw is None:
        return []
    items = raw if isinstance(raw, (list, tuple)) else [raw]
    return [f for item in items if (f := normalize_generated_file(item))]


def is_http_url(url) -> bool:
    return isinstance(url, str) and urlparse(url.strip()).scheme in ("http", "https")


def extract_sources(message) -> list[dict]:
    """Return cleaned source dicts. Only http(s) URLs are kept (blocks javascript:/data: links)."""
    raw = message.additional_kwargs.get("sources")
    if not isinstance(raw, list):
        return []
    cleaned = []
    for s in raw:
        if isinstance(s, dict) and is_http_url(s.get("url")):
            cleaned.append({"title": str(s.get("title") or s["url"]).strip(), "url": str(s["url"]).strip()})
    return cleaned


def is_router_token(text) -> bool:
    return isinstance(text, str) and text.strip().lower() in ROUTE_TOKENS


def extract_image_src(message):
    data_uri = message.additional_kwargs.get("data_uri")
    if data_uri:
        return data_uri
    content = message.content
    if isinstance(content, str) and content.startswith("![Generated Image]"):
        match = re.match(r"!\[[^\]]*\]\(([^)\s]+)\)", content)
        if match:
            return match.group(1)
    return None


def stage_html(key: str, elapsed: int | None = None) -> str:
    css_class, label = STAGES[key]
    suffix = f" ({elapsed}s)" if elapsed and elapsed >= 3 else ""
    return (
        f'<div class="stage-pill {css_class}"><span class="stage-dot"></span>'
        f"<span>{html.escape(label + suffix)}</span></div>"
    )
