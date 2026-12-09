"""One place to read credentials: st.secrets first, then environment variables."""
import os


def get_secret(key: str, default: str = "") -> str:
    try:
        import streamlit as st

        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return os.getenv(key, default)
