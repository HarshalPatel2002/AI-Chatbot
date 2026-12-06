from langchain_core.messages import AIMessage
from langgraph.graph import END, START, StateGraph

from core.text import latest_question
from models import get_text_model
from state import State
from subgraph._shared import get_exa


def deepsearch(state: State):
    query = latest_question(state)
    exa = get_exa()

    run = exa.agent.runs.create(
        query=query,
        effort="high",
    )
    finished = exa.agent.runs.poll_until_finished(run.id)

    if finished.status != "completed":
        raise RuntimeError(f"Exa deep research failed with status: {finished.status}")

    output = finished.output
    sources = []
    if hasattr(output, "citations") and output.citations:
        for c in output.citations:
            sources.append({
                "title": getattr(c, "title", None) or getattr(c, "url", "Reference"),
                "url": getattr(c, "url", ""),
            })

    return {
        "research": str(output),
        "sources": sources,
    }


def llm(state: State):
    question = latest_question(state)
    research_text = state.get("research", "")
    sources = state.get("sources") or []

    prompt = f"""You are an expert research analyst.

User question:
{question}

Deep Research findings:
{research_text}

Synthesize the findings into a clear, comprehensive, well-structured report with headings, bullet points, and key takeaways.
"""

    response = get_text_model().invoke(prompt)
    ai_msg = AIMessage(
        content=response.content,
        additional_kwargs={"sources": sources},
    )
    return {"messages": [ai_msg]}


graph = StateGraph(State)
graph.add_node("deepsearch", deepsearch)
graph.add_node("llm", llm)
graph.add_edge(START, "deepsearch")
graph.add_edge("deepsearch", "llm")
graph.add_edge("llm", END)

text_to_deep_research = graph.compile()
