from exa_py import Exa

from core.errors import ConfigError
from models import get_secret


def get_exa() -> Exa:
    api_key = get_secret("EXA_API")
    if not api_key:
        raise ConfigError("Missing EXA_API key. Add it to .streamlit/secrets.toml or the environment.")
    return Exa(api_key=api_key)
