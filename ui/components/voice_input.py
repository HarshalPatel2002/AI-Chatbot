"""Voice microphone component. The UI lives in ui/voice_mic_component/index.html (single source of truth)."""
from pathlib import Path

import streamlit.components.v1 as components

COMPONENT_DIR = Path(__file__).resolve().parent.parent / "voice_mic_component"

voice_mic = components.declare_component("voice_mic", path=str(COMPONENT_DIR))
