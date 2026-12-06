from langchain_core.messages import AIMessage
from langgraph.graph import END, START, StateGraph

from core.text import latest_question
from models import get_text_model
from state import State
from subgraph._shared import get_exa


def websearch(state: State):
    query = latest_question(state)
    exa = get_exa()
    response = exa.search_and_contents(
        query,
        num_results=5,
        text={"max_characters": 2500},
    )

    formatted_blocks = []
    sources = []
    for idx, result in enumerate(response.results, start=1):
        title = getattr(result, "title", None) or f"Source {idx}"
        url = getattr(result, "url", "")
        snippet = (getattr(result, "text", "") or "").strip()
        sources.append({"title": title, "url": url})
        formatted_blocks.append(f"[{idx}] Title: {title}\nURL: {url}\nContent: {snippet}")

    search_context = "\n\n".join(formatted_blocks) if formatted_blocks else "No live web results found."
    return {
        "research": search_context,
        "sources": sources,
    }


def llm(state: State):
    question = latest_question(state)
    search_results = state.get("research", "")
    sources = state.get("sources") or []

    prompt = f"""You are a helpful, accurate research assistant.

Answer the user's question using ONLY the live web search results provided below.

User question:
{question}

Web search results:
{search_results}

Instructions:
- Provide a clear, direct, and well-structured answer.
- Cite sources inline using [1], [2], etc. matching the numbered results above.
- Do not fabricate facts not supported by the search results.
"""

    response = get_text_model().invoke(prompt)
    ai_msg = AIMessage(
        content=response.content,
        additional_kwargs={"sources": sources},
    )
    return {"messages": [ai_msg]}


graph = StateGraph(State)
graph.add_node("websearch", websearch)
graph.add_node("llm", llm)
graph.add_edge(START, "websearch")
graph.add_edge("websearch", "llm")
graph.add_edge("llm", END)

text_to_websearch = graph.compile()
