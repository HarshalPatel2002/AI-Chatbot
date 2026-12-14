# from langchain_core.messages import AIMessage, HumanMessage
# from langchain_core.runnables import RunnableConfig
# from langgraph.graph import END, START, StateGraph

# from core.text import build_model_history, content_to_text, split_image_notes
# from models import get_text_model, vision_model
# from state import State

# VISION_SYSTEM_PROMPT = (
#     "You are an accurate, observant multimodal AI assistant. Analyze the provided image(s) carefully and answer "
#     "the user's request. After your answer, add one final line that starts with 'IMAGE_NOTES:' followed by a "
#     "factual description of the image(s) in at most 60 words. That line is used for follow-up questions."
# )


# def chat_node(state: State, config: RunnableConfig):
#     messages = state.get("messages", [])
#     last_msg = messages[-1] if messages else None
#     # Image data travels in the run config, not in the message, so it is never written into the checkpoint DB.
#     image_uris = ((config or {}).get("configurable") or {}).get("image_data_uris") or []

#     if image_uris and isinstance(last_msg, HumanMessage):
#         raw = vision_model.invoke(
#             prompt_text=content_to_text(last_msg.content, sep="\n"),
#             image_data_uris=image_uris,
#             system_prompt=VISION_SYSTEM_PROMPT,
#         )
#         answer, notes = split_image_notes(raw)
#         return {"messages": [AIMessage(content=answer, additional_kwargs={"image_notes": notes} if notes else {})]}

#     response = get_text_model().invoke(build_model_history(messages))
#     return {"messages": [response]}


# graph = StateGraph(State)
# graph.add_node("chat_node", chat_node)
# graph.add_edge(START, "chat_node")
# graph.add_edge("chat_node", END)

# Text_to_text = graph.compile()
from langchain_core.messages import SystemMessage
from langgraph.graph import END, START, StateGraph

from core.text import build_model_history
from models import get_text_model
from state import State


def chat_node(state: State):
    history = build_model_history(state.get("messages", []))
    context_blocks = []

    if state.get("doc_context"):
        context_blocks.append(f"Uploaded Document Content:\n{state['doc_context']}")

    if state.get("img_context"):
        context_blocks.append(f"Previously Analyzed Image Details:\n{state['img_context']}")

    if context_blocks:
        ctx_msg = SystemMessage(
            content=(
                "Use the following context from files/images uploaded earlier in this "
                "conversation when answering follow-up questions:\n\n"
                + "\n\n---\n\n".join(context_blocks)
            )
        )
        history = [ctx_msg, *history]

    response = get_text_model().invoke(history)
    return {"messages": [response]}


graph = StateGraph(State)
graph.add_node("chat_node", chat_node)
graph.add_edge(START, "chat_node")
graph.add_edge("chat_node", END)

Text_to_text = graph.compile()