# import base64
# import os
# from functools import lru_cache

# import requests
# from dotenv import load_dotenv
# from requests.adapters import HTTPAdapter
# from urllib3.util.retry import Retry

# from core.errors import ConfigError, ProviderError
# from core.log import get_logger

# load_dotenv()
# log = get_logger(__name__)

# # Model ids are overridable so a retired/renamed model never requires a code change.
# TEXT_MODEL_ID = os.getenv("CF_TEXT_MODEL", "@cf/qwen/qwen3.8-27b")
# IMAGE_MODEL_ID = os.getenv("CF_IMAGE_MODEL", "@cf/black-forest-labs/flux-1-schnell")
# VISION_MODEL_ID = os.getenv("CF_VISION_MODEL", "@cf/meta/llama-3.2-11b-vision-instruct")
# HTTP_TIMEOUT = float(os.getenv("CF_HTTP_TIMEOUT", "60"))
# API_BASE = "https://api.cloudflare.com/client/v4/accounts"


# def get_secret(key: str, default: str = "") -> str:
#     """Read credentials from st.secrets first, falling back to environment variables."""
#     try:
#         import streamlit as st

#         if key in st.secrets:
#             return str(st.secrets[key])
#     except Exception:
#         pass
#     return os.getenv(key, default)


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
import binascii
import os
from functools import lru_cache
from typing import Optional

import requests
import streamlit as st
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from core.errors import ConfigError, ProviderError
from core.log import get_logger


log = get_logger(__name__)

# --------------------------------------------------
# CLOUDFLARE CONFIGURATION
# --------------------------------------------------

TEXT_MODEL_ID = os.getenv(
    "CF_TEXT_MODEL",
    "@cf/qwen/qwen3.8-27b"
)

IMAGE_MODEL_ID = os.getenv(
    "CF_IMAGE_MODEL",
    "@cf/black-forest-labs/flux-1-schnell"
)

VISION_MODEL_ID = os.getenv(
    "CF_VISION_MODEL",
    "@cf/meta/llama-3.2-11b-vision-instruct"
)

HTTP_TIMEOUT = float(os.getenv("CF_HTTP_TIMEOUT", "120"))

API_BASE = "https://api.cloudflare.com/client/v4/accounts"


# --------------------------------------------------
# STREAMLIT SECRETS / ENVIRONMENT VARIABLES
# --------------------------------------------------

def get_secret(key: str, default: str = "") -> str:
    """
    Load credentials from Streamlit Secrets first.
    Fall back to environment variables.
    """

    try:
        if key in st.secrets:
            value = st.secrets[key]

            if value is not None:
                return str(value)

    except Exception:
        pass

    return os.getenv(key, default)


def _credentials() -> tuple[str, str]:
    account_id = get_secret("CF_ACCOUNT_ID")
    api_token = get_secret("CF_API_TOKEN")

    if not account_id or not api_token:
        raise ConfigError(
            "Missing Cloudflare credentials. "
            "Add CF_ACCOUNT_ID and CF_API_TOKEN "
            "to .streamlit/secrets.toml or environment variables."
        )

    return account_id, api_token


# --------------------------------------------------
# HTTP SESSION WITH RETRIES
# --------------------------------------------------

@lru_cache(maxsize=1)
def _session() -> requests.Session:

    session = requests.Session()

    retry = Retry(
        total=3,
        connect=3,
        read=0,
        status=3,
        backoff_factor=1.0,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"POST"}),
        respect_retry_after_header=True,
    )

    adapter = HTTPAdapter(max_retries=retry)

    session.mount("https://", adapter)

    return session


# --------------------------------------------------
# COMMON CLOUDFLARE REQUEST FUNCTION
# --------------------------------------------------

def _post_json(url: str, token: str, payload: dict) -> dict:
    """
    Send a POST request to Cloudflare Workers AI.
    Never expose credentials in error messages.
    """

    try:

        response = _session().post(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=HTTP_TIMEOUT,
        )

    except requests.RequestException as exc:

        log.warning(
            "Cloudflare request failed: %s",
            type(exc).__name__,
        )

        raise ProviderError(
            "Could not reach Cloudflare Workers AI. Please try again."
        ) from None

    if response.status_code >= 400:

        log.warning(
            "Cloudflare returned HTTP %s",
            response.status_code,
        )

        raise ProviderError(
            f"Cloudflare Workers AI returned HTTP {response.status_code}."
        )

    try:

        data = response.json()

    except ValueError:

        raise ProviderError(
            "Cloudflare Workers AI returned an unreadable response."
        ) from None

    if not isinstance(data, dict):
        raise ProviderError(
            "Cloudflare Workers AI returned an invalid response."
        )

    if data.get("success") is False:
        errors = data.get("errors") or []
        error_message = (
            errors[0].get("message", "Unknown API error")
            if errors and isinstance(errors[0], dict)
            else "Unknown API error"
        )

        log.warning(
            "Cloudflare API error: %s",
            error_message[:200],
        )

        raise ProviderError(
            "Cloudflare Workers AI could not process the request."
        )

    return data


# --------------------------------------------------
# IMAGE GENERATION MODEL
# --------------------------------------------------

class CloudflareImageModel:

    def __init__(self, model: Optional[str] = None):

        self.model = model or IMAGE_MODEL_ID

    def generate(self, prompt: str, steps: int = 4) -> bytes:

        if not prompt or not prompt.strip():
            raise ValueError("Image prompt cannot be empty.")

        if not isinstance(steps, int) or not 1 <= steps <= 20:
            raise ValueError("Steps must be an integer between 1 and 20.")

        account_id, token = _credentials()

        url = (
            f"{API_BASE}/{account_id}/ai/run/{self.model}"
        )

        payload = {
            "prompt": prompt,
            "steps": steps,
        }

        data = _post_json(url, token, payload)

        try:

            image_base64 = data["result"]["image"]

            if not isinstance(image_base64, str):
                raise ValueError("Invalid image data.")

            image_bytes = base64.b64decode(
                image_base64,
                validate=True,
            )

            if not image_bytes:
                raise ValueError("Empty image.")

            return image_bytes

        except (KeyError, TypeError, ValueError, binascii.Error):

            raise ProviderError(
                "The Cloudflare image service returned no valid image."
            ) from None


# --------------------------------------------------
# VISION MODEL
# --------------------------------------------------

class CloudflareVisionModel:
    """
    Llama Vision using Cloudflare's OpenAI-compatible
    chat completions endpoint.
    """

    def __init__(self, model: Optional[str] = None):

        self.model = model or VISION_MODEL_ID

    def invoke(
        self,
        prompt_text: str,
        image_data_uris: list[str],
        system_prompt: str = "",
    ) -> str:

        if not image_data_uris:
            raise ValueError("At least one image is required.")

        account_id, token = _credentials()

        parts = [
            {
                "type": "text",
                "text": prompt_text or "Analyze the attached image(s).",
            }
        ]

        parts += [
            {
                "type": "image_url",
                "image_url": {
                    "url": uri,
                },
            }
            for uri in image_data_uris
        ]

        messages = []

        if system_prompt:
            messages.append(
                {
                    "role": "system",
                    "content": system_prompt,
                }
            )

        messages.append(
            {
                "role": "user",
                "content": parts,
            }
        )

        url = (
            f"{API_BASE}/{account_id}/ai/v1/chat/completions"
        )

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.4,
            "max_tokens": 1536,
        }

        data = _post_json(url, token, payload)

        choices = data.get("choices") or []

        if choices:
            return (
                choices[0]
                .get("message", {})
                .get("content", "")
                or ""
            )

        return (
            data.get("result", {})
            .get("response", "")
            or ""
        )


# --------------------------------------------------
# TEXT GENERATION MODEL
# --------------------------------------------------

@lru_cache(maxsize=1)
def get_text_model():
    """
    Initialize the LangChain Cloudflare model lazily.
    """

    try:

        from langchain_cloudflare.chat_models import (
            ChatCloudflareWorkersAI,
        )

    except ImportError:

        raise ConfigError(
            "Missing langchain-cloudflare package. "
            "Install it using pip install langchain-cloudflare."
        ) from None

    account_id, token = _credentials()

    return ChatCloudflareWorkersAI(
        account_id=account_id,
        api_token=token,
        model=TEXT_MODEL_ID,
        temperature=0.7,
    )


# --------------------------------------------------
# MODEL INSTANCES
# --------------------------------------------------

img_model = CloudflareImageModel()

vision_model = CloudflareVisionModel()
