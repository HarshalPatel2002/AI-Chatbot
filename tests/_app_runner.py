"""Executed in a subprocess by test_app_smoke.py. Runs app.py against stubbed Streamlit/LangGraph.

Stubs are used because the real packages (and network) are not needed to catch import errors, typos and
state-flow bugs in the UI layer. This does NOT replace manual testing in a real browser.
"""
import runpy
import sys
import types
from types import SimpleNamespace
from unittest.mock import MagicMock

ROOT = sys.argv[1]
sys.path.insert(0, ROOT)


class AIMessage:
    type = "ai"

    def __init__(self, content="", additional_kwargs=None):
        self.content, self.additional_kwargs = content, additional_kwargs or {}


class HumanMessage:
    type = "human"

    def __init__(self, content="", additional_kwargs=None):
        self.content, self.additional_kwargs = content, additional_kwargs or {}


st = MagicMock(name="streamlit")
st.session_state = {}
st.query_params = {}
st.chat_input.return_value = None
st.button.return_value = False
st.sidebar.button.return_value = False
st.columns.side_effect = lambda spec, **k: [MagicMock() for _ in range(spec if isinstance(spec, int) else len(spec))]
st.sidebar.columns.side_effect = st.columns.side_effect
st.dialog = lambda *a, **k: (lambda fn: fn)
st.secrets = {}
st.rerun = MagicMock(name="rerun")
sig_mod = MagicMock()
sys.modules.update({
    "streamlit": st,
    "streamlit.components": MagicMock(),
    "streamlit.components.v1": sig_mod,
    "langchain_core": types.ModuleType("langchain_core"),
    "langchain_core.messages": SimpleNamespace(AIMessage=AIMessage, HumanMessage=HumanMessage),
})
sig_mod.declare_component.return_value = MagicMock(return_value=None)

chatbot = MagicMock(name="chatbot")
events = [
    ("updates", {"router": {"route": "text_to_text", "refined_query": "hi"}}),
    ("messages", (AIMessage("Hello "), {"langgraph_node": "text_to_text"})),
    ("messages", (AIMessage("world"), {"langgraph_node": "text_to_text"})),
]
chatbot.stream.side_effect = lambda *a, **k: iter(events)
chatbot.get_state.return_value = SimpleNamespace(values={"messages": []})
sys.modules["main"] = SimpleNamespace(chatbot=chatbot, delete_thread_checkpoints=lambda tid: None)

# 1) Fresh guest session renders the welcome screen without touching the database.
runpy.run_path(f"{ROOT}/app.py", run_name="__main__")
ss = st.session_state
assert ss["user"] is None and ss["guest_id"].startswith("guest_"), "guest id missing"
assert ss["is_generating"] is False and ss["theme"] == "Default"

# 2) A queued message is generated through the worker thread and recorded exactly once.
tid = ss["thread_id"]
ss["message_history"].append({"role": "user", "type": "text", "content": "hi", "attachments": []})
ss["chat_threads"].append(tid)
ss["chat_titles"][tid] = "hi"
ss["pending"] = {"thread_id": tid, "content": "hi", "kwargs": {"attachments": []}, "image_data_uris": [], "warnings": []}
ss["is_generating"] = True
runpy.run_path(f"{ROOT}/app.py", run_name="__main__")
reply = ss["thread_histories"][tid][-1]
assert reply["role"] == "assistant" and reply["content"] == "Hello world", reply
assert ss["is_generating"] is False and ss["pending"] is None
assert chatbot.stream.call_args.kwargs["config"]["configurable"]["thread_id"].startswith("guest_")

# 3) An exception in the graph yields a safe message, never the raw error text.
chatbot.stream.side_effect = RuntimeError("https://api.cloudflare.com/client/v4/accounts/" + "a" * 32 + "/ai/run")
ss["pending"] = {"thread_id": tid, "content": "again", "kwargs": {"attachments": []}, "image_data_uris": [], "warnings": []}
ss["is_generating"] = True
runpy.run_path(f"{ROOT}/app.py", run_name="__main__")
err = ss["thread_histories"][tid][-1]["content"]
assert "cloudflare" not in err.lower() and "⚠️" in err, err

# 4) An interrupted run (BaseException from the Streamlit script runner) still records a partial reply.
class _Interrupt(BaseException):
    pass

def _boom(*a, **k):
    raise _Interrupt()
chatbot.stream.side_effect = _boom
ss["pending"] = {"thread_id": tid, "content": "x", "kwargs": {"attachments": []}, "image_data_uris": [], "warnings": []}
ss["is_generating"] = True
try:
    runpy.run_path(f"{ROOT}/app.py", run_name="__main__")
except BaseException:
    pass
assert ss["is_generating"] is False and ss["pending"] is None, "state not cleaned after interruption"
print("APP SMOKE OK")
