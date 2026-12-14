import base64

from langchain_core.messages import AIMessage
from langgraph.graph import END, START, StateGraph

from core.media import sniff_image_mime
from core.text import latest_question
from models import img_model
from state import State


def generate_img(state: State):
    prompt = latest_question(state)
    # img_bytes = img_model.generate(prompt=prompt)
    img_bytes = img_model.invoke(prompt)
    mime = sniff_image_mime(img_bytes)  # Workers AI may return JPEG or PNG; never assume
    data_uri = f"data:{mime};base64,{base64.b64encode(img_bytes).decode('ascii')}"
    return {"messages": [AIMessage(content="", additional_kwargs={"data_uri": data_uri, "prompt_used": prompt})]}


graph = StateGraph(State)
graph.add_node("generate_img", generate_img)
graph.add_edge(START, "generate_img")
graph.add_edge("generate_img", END)

text_to_img = graph.compile()
