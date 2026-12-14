from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph

from core.text import latest_question
from models import vision_model
from state import State

SYSTEM_PROMPT = (
    "You are a precise multimodal visual assistant. Analyze the provided image(s) "
    "and answer the user's request accurately. If extracting text, receipts, or code, "
    "preserve formatting cleanly."
)


def analyze_img(state: State):
    prompt = latest_question(state) or "Describe this image in detail."
    images = state.get("images") or []

    if not images:
        return {"messages": [AIMessage(content="Please upload an image first.")]}

    content = [{"type": "text", "text": prompt}]
    for data_uri in images:
        content.append({"type": "image_url", "image_url": {"url": data_uri}})

    response = vision_model.invoke([
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=content),
    ])

    return {
        "messages": [AIMessage(content=response.content)],
        "img_context": response.content,
    }


graph = StateGraph(State)
graph.add_node("analyze_img", analyze_img)
graph.add_edge(START, "analyze_img")
graph.add_edge("analyze_img", END)

img_to_text = graph.compile()