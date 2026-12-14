from core.media import safe_image_mime
from ui.config.constants import DOC_EXTS, IMAGE_EXTS, MAX_CHARS_PER_FILE, MAX_TOTAL_DOC_CHARS
from ui.utils.helpers import extract_text, file_ext, to_data_uri


def process_uploads(files):
    attachments, doc_blocks, image_uris, doc_files, warnings = [], [], [], [], []   
    budget = MAX_TOTAL_DOC_CHARS

    for upload in files:
        name = upload.name
        ext = file_ext(name)
        data = upload.getvalue()
        size = len(data)

        if ext in IMAGE_EXTS:
            # Whitelist the MIME type: the browser-supplied value is never trusted or embedded as-is.
            mime = safe_image_mime(upload.type, default=f"image/{'jpeg' if ext == 'jpg' else ext}")
            uri = to_data_uri(data, mime)
            image_uris.append(uri)
            # Store the data URI once (no duplicate raw bytes) to keep saved history small.
            attachments.append({"name": name, "ext": ext, "size": size, "kind": "image", "mime": mime, "data_uri": uri})
            continue

        if ext in DOC_EXTS:
            try:
                text = extract_text(ext, data).strip()
                if not text:
                    text = "(No extractable text was found in this file.)"
                    warnings.append(f"No readable text found in {name}.")
            except Exception as exc:
                text = f"(Text could not be extracted from this file: {exc})"
                warnings.append(f"Couldn't read {name}: {exc}")

            limit = min(MAX_CHARS_PER_FILE, max(budget, 0))
            if len(text) > limit:
                text = text[:limit].rstrip() + "\n...[truncated]"
                warnings.append(f"{name} was truncated to fit the context limit.")
            budget -= len(text)

            doc_blocks.append(f"[Attached File: {name}]\n{text}")
            attachments.append({"name": name, "ext": ext, "size": size, "kind": "doc", "mime": upload.type or ""})
            doc_files.append({"name": name, "bytes": data})
            continue

        warnings.append(f"Skipped unsupported file: {name}")

    return attachments, doc_blocks, image_uris, doc_files, warnings


def build_message_parts(prompt_text, doc_blocks, attachments):
    """Return (message text, additional_kwargs). Image data is deliberately NOT put in the message."""
    full_text = prompt_text
    if doc_blocks:
        full_text += "\n\n" + "\n\n".join(doc_blocks)
    kwargs = {"attachments": [{"name": a["name"], "type": a["ext"], "size": a["size"]} for a in attachments]}
    return full_text, kwargs
