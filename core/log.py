"""Logging with secret redaction. Provider URLs contain the Cloudflare account id, so it is masked everywhere."""
import logging
import os
import re

_ACCOUNT_RE = re.compile(r"(/accounts/)[0-9a-fA-F]{32}")
_BEARER_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]+")
_configured = False


def redact(text: str) -> str:
    text = _ACCOUNT_RE.sub(r"\1***", text)
    return _BEARER_RE.sub(r"\1***", text)


class RedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return redact(super().format(record))


def get_logger(name: str) -> logging.Logger:
    global _configured
    if not _configured:
        handler = logging.StreamHandler()
        handler.setFormatter(RedactingFormatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        root = logging.getLogger()
        root.handlers = [handler]
        root.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
        _configured = True
    return logging.getLogger(name)
