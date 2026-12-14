# import base64
# import os
# from functools import lru_cache

# import requests
# from dotenv import load_dotenv
# from requests.adapters import HTTPAdapter
# from urllib3.util.retry import Retry

# from core.errors import ConfigError, ProviderError
# from core.log import get_logger
# from core.secrets import get_secret  # noqa: F401  (re-exported: subgraph/_shared imports it from here)

# load_dotenv()
# log = get_logger(__name__)

# # Model ids are overridable so a retired/renamed model never requires a code change.
# TEXT_MODEL_ID = os.getenv("CF_TEXT_MODEL", "@cf/qwen/qwen3.8-27b")
# IMAGE_MODEL_ID = os.getenv("CF_IMAGE_MODEL", "@cf/black-forest-labs/flux-1-schnell")
# VISION_MODEL_ID = os.getenv("CF_VISION_MODEL", "@cf/meta/llama-3.2-11b-vision-instruct")
# HTTP_TIMEOUT = float(os.getenv("CF_HTTP_TIMEOUT", "60"))
# API_BASE = "https://api.cloudflare.com/client/v4/accounts"


# def _credentials() -> tuple[str, str]:
#     account_id, api_token = get_secret("CF_ACCOUNT_ID"), get_secret("CF_API_TOKEN")
#     if not account_id or not api_token:
#         raise ConfigError("Missing CF_ACCOUNT_ID or CF_API_TOKEN. Add them to .streamlit/secrets.toml or the environment.")
#     return account_id, api_token


# @lru_cache(maxsize=1)
# def _session() -> requests.Session:
#     session = requests.Session()
#     retry = Retry(
#         total=3,
#         backoff_factor=1.0,
#         status_forcelist=(429, 500, 502, 503, 504),
#         allowed_methods=frozenset({"POST"}),
#         respect_retry_after_header=True,
#     )
#     session.mount("https://", HTTPAdapter(max_retries=retry))
#     return session


# def _post_json(url: str, token: str, payload: dict) -> dict:
#     """POST and return JSON. Raises ProviderError with a message that never contains the URL or credentials."""
#     try:
#         response = _session().post(
#             url, headers={"Authorization": f"Bearer {token}"}, json=payload, timeout=HTTP_TIMEOUT
#         )
#     except requests.RequestException as exc:
#         log.warning("Cloudflare request failed: %s", type(exc).__name__)
#         raise ProviderError("Could not reach Cloudflare Workers AI. Please try again.") from None
#     if response.status_code >= 400:
#         log.warning("Cloudflare returned HTTP %s: %s", response.status_code, response.text[:300])
#         raise ProviderError(f"Cloudflare Workers AI returned HTTP {response.status_code}.")
#     try:
#         return response.json()
#     except ValueError:
#         raise ProviderError("Cloudflare Workers AI returned an unreadable response.") from None


# class CloudflareImageModel:
#     def __init__(self, model: str | None = None):
#         self.model = model or IMAGE_MODEL_ID

#     def generate(self, prompt: str, steps: int = 4) -> bytes:
#         account_id, token = _credentials()
#         data = _post_json(f"{API_BASE}/{account_id}/ai/run/{self.model}", token, {"prompt": prompt, "steps": steps})
#         try:
#             return base64.b64decode(data["result"]["image"])
#         except (KeyError, TypeError, ValueError):
#             raise ProviderError("The image service returned no image.") from None


# class CloudflareVisionModel:
#     """Llama 3.2 Vision via Cloudflare's OpenAI-compatible chat completions endpoint."""

#     def __init__(self, model: str | None = None):
#         self.model = model or VISION_MODEL_ID

#     def invoke(self, prompt_text: str, image_data_uris: list[str], system_prompt: str = "") -> str:
#         account_id, token = _credentials()
#         parts: list[dict] = [{"type": "text", "text": prompt_text or "Analyze the attached image(s)."}]
#         parts += [{"type": "image_url", "image_url": {"url": uri}} for uri in image_data_uris]
#         messages = ([{"role": "system", "content": system_prompt}] if system_prompt else []) + [
#             {"role": "user", "content": parts}
#         ]
#         data = _post_json(
#             f"{API_BASE}/{account_id}/ai/v1/chat/completions",
#             token,
#             {"model": self.model, "messages": messages, "temperature": 0.4, "max_tokens": 1536},
#         )
#         choices = data.get("choices") or []
#         if choices:
#             return choices[0].get("message", {}).get("content", "") or ""
#         return (data.get("result") or {}).get("response", "") or ""


# @lru_cache(maxsize=1)
# def get_text_model():
#     """Built lazily so importing this module never fails (or reads secrets) before the first request."""
#     from langchain_cloudflare.chat_models import ChatCloudflareWorkersAI

#     account_id, token = _credentials()
#     return ChatCloudflareWorkersAI(account_id=account_id, api_token=token, model=TEXT_MODEL_ID, temperature=0.7)


# img_model = CloudflareImageModel()
# vision_model = CloudflareVisionModel()
import base64

import requests
from dotenv import load_dotenv
from langchain_cloudflare.chat_models import ChatCloudflareWorkersAI
from langchain_core.runnables import chain

from core.errors import ConfigError, ProviderError
from core.secrets import get_secret

load_dotenv() 
CF_ACCOUNT_ID = get_secret("CF_ACCOUNT_ID")
CF_API_TOKEN = get_secret("CF_API_TOKEN")
if not CF_ACCOUNT_ID or not CF_API_TOKEN:
    # Fail fast with a readable message instead of an obscure error from the SDK.
    raise ConfigError("Missing CF_ACCOUNT_ID or CF_API_TOKEN. Add them to .streamlit/secrets.toml, .env or Streamlit Cloud Secrets.")

TEXT_MODEL_ID = get_secret("CF_TEXT_MODEL") or "@cf/qwen/qwen3.8-27b"
VISION_MODEL_ID = get_secret("CF_VISION_MODEL") or "@cf/google/gemma-4-26b-a4b-it"
IMAGE_MODEL_ID = get_secret("CF_IMAGE_MODEL") or "@cf/black-forest-labs/flux-1-schnell"

text_model = ChatCloudflareWorkersAI(
    model=TEXT_MODEL_ID,
    account_id=CF_ACCOUNT_ID,
    api_token=CF_API_TOKEN,
    temperature=0.7,
)

vision_model = ChatCloudflareWorkersAI(
    model=VISION_MODEL_ID,
    account_id=CF_ACCOUNT_ID,
    api_token=CF_API_TOKEN,
    temperature=0.2,
)


def get_text_model():
    """Compatibility: main.py and the subgraphs call get_text_model(); it simply returns the shared instance."""
    return text_model


@chain
def img_model(prompt: str) -> bytes:
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/ai/run/{IMAGE_MODEL_ID}"
    try:
        res = requests.post(
            url,
            headers={"Authorization": f"Bearer {CF_API_TOKEN}"},
            json={"prompt": prompt, "steps": 4},
            timeout=60,
        )
        res.raise_for_status()
        return base64.b64decode(res.json()["result"]["image"])
    except requests.RequestException as exc:
        # Never put the exception text in the message: it contains the URL with your account id.
        status = getattr(exc.response, "status_code", "network error")
        raise ProviderError(f"Image generation failed ({status}).") from None
    except (KeyError, TypeError, ValueError):
        raise ProviderError("The image service returned no image.") from None