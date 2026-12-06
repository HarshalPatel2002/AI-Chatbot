import base64
import html
import inspect
from urllib.parse import urlparse

import streamlit as st

from core.media import is_safe_image_uri, safe_image_mime
from ui.config.constants import AI_TAG_HTML, FILE_ICONS, STARTER_PROMPTS
from ui.services.message_service import queue_message
from ui.utils.helpers import decode_data_uri, file_ext, format_size, is_http_url

DOWNLOAD_IGNORE_SUPPORTED = "on_click" in inspect.signature(st.download_button).parameters


def download_button(label, data, file_name, mime, key):
    kwargs = {"label": label, "data": data, "file_name": file_name, "mime": mime, "key": key}
    if DOWNLOAD_IGNORE_SUPPORTED:
        kwargs["on_click"] = "ignore"
    st.download_button(**kwargs)


def render_sources(sources: list[dict]):
    cards = []
    for src in (sources or [])[:5]:
        url = (src.get("url") or "").strip()
        if not is_http_url(url):
            continue
        title = html.escape(src.get("title") or url)
        domain = html.escape(urlparse(url).netloc.replace("www.", "") or "web")
        cards.append(
            f'<a class="source-card" href="{html.escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">'
            f'<div class="source-domain">[{len(cards) + 1}] {domain}</div>'
            f'<div class="source-title">{title}</div></a>'
        )
    if cards:
        st.markdown(f'<div class="sources-row">{"".join(cards)}</div>', unsafe_allow_html=True)


def _image_uri(attachment: dict):
    uri = attachment.get("data_uri")
    if not uri and attachment.get("bytes"):  # history saved by older versions
        mime = safe_image_mime(attachment.get("mime"))
        uri = f"data:{mime};base64,{base64.b64encode(attachment['bytes']).decode('ascii')}"
    return uri if is_safe_image_uri(uri) else None


def render_user_message(message):
    with st.chat_message("user", avatar="👤"):
        attachments = message.get("attachments") or []
        cards = []
        for a in attachments:
            name = html.escape(a.get("name", "File"))
            if a.get("kind") == "image":
                uri = _image_uri(a)
                if uri:
                    cards.append(
                        f'<div class="user-media-card" title="{name}">'
                        f'<img src="{html.escape(uri, quote=True)}" alt="{name}" /></div>'
                    )
            else:
                ext = html.escape((a.get("ext") or "FILE").upper())
                icon = FILE_ICONS.get(a.get("ext", ""), "📎")
                cards.append(
                    f'<div class="user-doc-card" title="{name} ({format_size(a.get("size", 0))})">'
                    f'<div class="user-doc-ext">{icon} {ext}</div><div class="user-doc-name">{name}</div></div>'
                )
        if cards:
            st.markdown(f'<div class="user-media-grid">{"".join(cards)}</div>', unsafe_allow_html=True)
        if message.get("content"):
            st.markdown(message["content"])


def render_assistant_message(message, key):
    with st.chat_message("assistant", avatar="🤖"):
        st.markdown(AI_TAG_HTML, unsafe_allow_html=True)
        render_sources(message.get("sources") or [])
        if message.get("content"):
            st.markdown(message["content"])
        if message.get("image_src"):
            data, mime = decode_data_uri(message["image_src"])
            st.image(data if data else message["image_src"], caption="FLUX.1-schnell Render", width=540)
            if data:
                mime = safe_image_mime(mime)
                ext = mime.split("/")[-1].replace("jpeg", "jpg")
                download_button("⬇ Download Image", data, f"generated-image.{ext}", mime, f"{key}_img")
        for idx, item in enumerate(message.get("files") or []):
            ext = file_ext(item["name"])
            icon = FILE_ICONS.get(ext, "📁")
            st.markdown(
                f'<div class="ai-file-card"><span>{icon}</span>'
                f'<span><strong>{html.escape(item["name"])}</strong> '
                f'<span class="chip-size">({ext.upper() or "FILE"} · {format_size(len(item["bytes"]))})</span></span></div>',
                unsafe_allow_html=True,
            )
            download_button(f"⬇ Download {item['name']}", item["bytes"], item["name"], item["mime"], f"{key}_f_{idx}")


def render_welcome():
    st.markdown(
        """
        <div class="empty-container">
            <div class="orb-wrapper"><div class="orb-ring"></div><div class="orb-core"></div></div>
            <div class="welcome-heading">Welcome to <span class="welcome-brand">Chatbot</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    cols = st.columns(len(STARTER_PROMPTS), gap="small")
    for idx, (label, prompt) in enumerate(STARTER_PROMPTS):
        with cols[idx]:
            if st.button(label, key=f"starter_{idx}", use_container_width=True):
                queue_message(prompt, [], [])
