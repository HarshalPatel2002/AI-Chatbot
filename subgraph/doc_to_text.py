import io

import docx
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from pypdf import PdfReader

from core.text import latest_question
from models import text_model
from state import State

SYSTEM_PROMPT = """You are a precise document and visual analysis assistant.
Always format your response using clean, well-organized Markdown:
- Start with a brief 1–2 sentence overview.
- Use `##` or `###` headings to separate major sections or topics.
- Use bullet points (`-`) with **bold lead-ins** for key points, facts, or extracted items.
- Use Markdown tables when presenting structured data, comparisons, or key-value fields.
- Use fenced code blocks for any code, JSON, or raw formulas.
Never output unformatted walls of plain text."""


def _extract_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    pages = []
    for i, page in enumerate(reader.pages):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(f"--- Page {i + 1} ---\n{text}")
    return "\n\n".join(pages)


def _extract_docx(file_bytes: bytes) -> str:
    doc = docx.Document(io.BytesIO(file_bytes))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def analyze_doc(state: State):
    prompt = latest_question(state) or "Summarize and extract the key information from this document."
    docs = state.get("docs") or []

    if not docs:
        return {"messages": [AIMessage(content="Please upload a document first.")]}

    extracted_blocks = []
    for item in docs:
        name = item.get("name", "document").lower()
        raw = item.get("bytes", b"")

        if name.endswith(".pdf"):
            text = _extract_pdf(raw)
        elif name.endswith(".docx"):
            text = _extract_docx(raw)
        else:
            text = raw.decode("utf-8", errors="ignore").strip()

        if text:
            extracted_blocks.append(f"File: {item.get('name', 'document')}\n{text}")

    if not extracted_blocks:
        return {"messages": [AIMessage(content="Could not extract readable text from the uploaded file.")]}

    full_text = "\n\n".join(extracted_blocks)[:24000]
    response = text_model.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Document Content:\n{full_text}\n\nUser Request: {prompt}"),
    ])
    return {
        "messages": [AIMessage(content=response.content)],
        "doc_context": full_text,
    }


graph = StateGraph(State)
graph.add_node("analyze_doc", analyze_doc)
graph.add_edge(START, "analyze_doc")
graph.add_edge("analyze_doc", END)

doc_to_text = graph.compile()