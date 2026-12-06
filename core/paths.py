"""Filesystem locations. Set CHATBOT_DATA_DIR to keep databases outside the source tree (e.g. a Docker volume)."""
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    path = Path(os.getenv("CHATBOT_DATA_DIR") or PROJECT_ROOT / "chat_storage")
    path.mkdir(parents=True, exist_ok=True)
    return path
