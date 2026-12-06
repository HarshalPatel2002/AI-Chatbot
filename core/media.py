"""Image helpers: detect the real type from bytes and whitelist what may be embedded in HTML."""
import re

ALLOWED_IMAGE_MIMES = {"image/png", "image/jpeg", "image/webp", "image/gif"}
_SAFE_DATA_URI = re.compile(r"^data:image/(?:png|jpeg|webp|gif);base64,[A-Za-z0-9+/=\s]+$")


def sniff_image_mime(data: bytes, default: str = "image/png") -> str:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    return default


def safe_image_mime(mime: str | None, default: str = "image/png") -> str:
    mime = (mime or "").lower().strip()
    return "image/jpeg" if mime == "image/jpg" else (mime if mime in ALLOWED_IMAGE_MIMES else default)


def is_safe_image_uri(uri) -> bool:
    return isinstance(uri, str) and bool(_SAFE_DATA_URI.match(uri))
