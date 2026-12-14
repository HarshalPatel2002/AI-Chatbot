DOC_EXTS = {"pdf", "docx", "txt", "csv", "md"}
IMAGE_EXTS = {"png", "jpg", "jpeg", "webp"}
ACCEPTED_FILE_TYPES = ["pdf", "docx", "txt", "csv", "md", "png", "jpg", "jpeg", "webp"]

DEFAULT_FILE_PROMPT = "Analyze the attached file(s)."

ROUTER_NODE_NAMES = {"router", "route", "classifier", "intent_router", "decide_route"}
ROUTE_TOKENS = {"normal", "text_to_text", "text_to_image", "web_search", "deep_research", "img_to_text", "doc_to_text"}

MAX_CHARS_PER_FILE = 40_000
MAX_TOTAL_DOC_CHARS = 80_000

THEMES = ("Default", "Day", "Night")

STARTER_PROMPTS = [
    ("🎨 Generate Art", "Generate a futuristic neon-lit floating observatory above misty mountains at dusk"),
    ("🌐 Live Web Search", "What are the most important AI model releases and breakthroughs this week?"),
    ("🔬 Deep Research", "Compare solid-state vs lithium-iron-phosphate EV batteries in 2026 across cost and energy density"),
    ("⚡ Code & Architecture", "Design a clean Python async rate limiter using token bucket algorithm with unit tests"),
]

FILE_ICONS = {
    "pdf": "📕",
    "docx": "📘",
    "doc": "📘",
    "xlsx": "📗",
    "xls": "📗",
    "csv": "📊",
    "txt": "📄",
    "md": "📝",
    "zip": "🗜️",
}

STAGES = {
    "deep_research": ("stage-research", "🔬 Deep Research — Analyzing multiple sources..."),
    "text_to_image": ("stage-image", "🎨 FLUX.1 — Generating image..."),
    "web_search": ("stage-web", "🌐 Web Search — Gathering live results..."),
    "text_to_text": ("stage-think", "⚡ Thinking..."),
    "img_to_text": ("stage-think", "🖼️ Gemma — Analysing image..."),
    "doc_to_text": ("stage-think", "📄 Reading document..."),
}

AI_TAG_HTML = '<div class="ai-identity-tag"><span class="status-dot"></span> Chatbot</div>'
