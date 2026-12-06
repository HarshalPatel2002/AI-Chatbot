from typing import Annotated, TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class State(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]
    route: str
    refined_query: str
    research: str
    sources: list[dict]
