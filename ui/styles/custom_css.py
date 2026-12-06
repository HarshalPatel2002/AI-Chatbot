"""Static stylesheet. Colours are NEVER hard-coded here: they come from CSS variables defined per theme in
ui/styles/themes.py (root_block). Switching theme only swaps a ~1 KB :root block."""
from ui.styles.themes import root_block

STATIC_CSS = r"""
    
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:ital,wght@0,300;0,400;0,500;0,600;0,700;1,400&family=JetBrains+Mono:wght@400;500;600&display=swap');

        

        html,
        body,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"] {
            background-color: var(--bg-base) !important;
            color: var(--text-primary) !important;
            font-family: 'Plus Jakarta Sans', -apple-system, sans-serif;
            background-image:
                radial-gradient(circle at 50% -10%, var(--glow-1) 0%, transparent 60%),
                radial-gradient(circle at 85% 40%, var(--glow-2) 0%, transparent 50%),
                radial-gradient(circle at 15% 75%, var(--glow-3) 0%, transparent 45%),
                linear-gradient(var(--grid-line) 1px, transparent 1px),
                linear-gradient(90deg, var(--grid-line) 1px, transparent 1px);
            background-size: 100% 100%, 100% 100%, 100% 100%, 40px 40px, 40px 40px;
            background-attachment: fixed;
        }

        header[data-testid="stHeader"] {
            background: transparent !important;
        }
        footer {
            visibility: hidden;
        }

        .block-container {
            max-width: 900px !important;
            padding-top: 1.5rem !important;
            padding-bottom: 8.5rem !important;
        }

        [data-testid="stMain"]:not(:has(.empty-container)) .block-container::after {
            content: "";
            display: block;
            height: calc(100vh - 260px);
            pointer-events: none;
        }

        #gemini-scroll-fade-veil {
            position: fixed;
            bottom: 0;
            left: var(--sidebar-w, 0px);
            right: 0;
            height: 124px;
            pointer-events: none;
            z-index: 105;
            background: linear-gradient(
                to bottom,
                rgba(var(--veil-rgb), 0) 0%,
                rgba(var(--veil-rgb), 0.82) 60%,
                rgba(var(--veil-rgb), 0.96) 100%
            );
            -webkit-mask-image: linear-gradient(to top, #000 72%, transparent);
            mask-image: linear-gradient(to top, #000 72%, transparent);
            backdrop-filter: blur(14px);
            -webkit-backdrop-filter: blur(14px);
            transition: opacity 0.35s ease;
        }

        

        

        [data-testid="stMain"]:has(.empty-container) #gemini-scroll-fade-veil {
            opacity: 0 !important;
        }

        #gemini-scroll-down-btn {
            position: fixed;
            bottom: 96px;
            left: calc(50% + var(--sidebar-w, 0px) / 2); transform: translateX(-50%) translateY(8px);
            width: 34px;
            height: 34px;
            border-radius: 50%;
            background: var(--bg-input);
            border: 1px solid var(--border-glow);
            color: var(--text-primary);
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            z-index: 120;
            opacity: 0;
            pointer-events: none;
            backdrop-filter: blur(12px);
            box-shadow: var(--shadow-pop);
            transition: opacity 0.22s ease, transform 0.22s ease, border-color 0.2s ease;
        }

        

        /* Chat Message Alignment: User = Right, Assistant = Left */
        div[data-testid="stChatMessage"] {
            display: flex !important;
            width: 100% !important;
            max-width: 100% !important;
            align-items: flex-start !important;
            gap: 10px !important;
            padding: 10px 16px !important;
            box-sizing: border-box !important;
            background: transparent !important;
        }

        div[data-testid="stChatMessage"] > div[data-testid="stChatMessageContent"] {
            flex: 0 1 auto !important;
            width: auto !important;
            max-width: 78% !important;
            min-width: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
            text-align: left !important;
            color: var(--text-primary) !important;
            overflow-wrap: anywhere !important;
        }

        div[data-testid="stChatMessage"]:has(
            > div[data-testid="stChatMessageContent"][aria-label="Chat message from assistant"]
        ) {
            flex-direction: row !important;
            justify-content: flex-start !important;
        }

        div[data-testid="stChatMessage"]:has(
            > div[data-testid="stChatMessageContent"][aria-label="Chat message from user"]
        ) {
            flex-direction: row-reverse !important;
            justify-content: flex-start !important;
        }

        div[data-testid="stChatMessage"]:has(
            > div[data-testid="stChatMessageContent"][aria-label="Chat message from user"]
        ) > div[data-testid="stChatMessageContent"] {
            width: fit-content !important;
            max-width: 72% !important;
            margin-left: auto !important;
            margin-right: 0 !important;
        }

        /* User Bubble */
        div[data-testid="stChatMessage"]:has(
            > div[data-testid="stChatMessageContent"][aria-label="Chat message from user"]
        ) [data-testid="stMarkdownContainer"]:has(> p) {
            display: inline-block !important;
            width: fit-content !important;
            max-width: 100% !important;
            padding: 10px 16px !important;
            background: var(--bg-user-bubble) !important;
            border-radius: 18px 18px 4px 18px !important;
            box-sizing: border-box !important;
        }

        div[data-testid="stChatMessage"]:has(
            > div[data-testid="stChatMessageContent"][aria-label="Chat message from user"]
        ) [data-testid="stMarkdownContainer"] p {
            color: var(--text-user-bubble) !important;
            margin: 0 !important;
            line-height: 1.6 !important;
        }

        /* Source Citation Cards (Perplexity-style) */
        .sources-row {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-bottom: 12px;
        }
        .source-card {
            display: flex;
            flex-direction: column;
            gap: 3px;
            width: 165px;
            padding: 8px 11px;
            border-radius: 12px;
            background: var(--bg-card);
            border: 1px solid var(--border-glow);
            text-decoration: none !important;
            transition: transform 0.16s ease, border-color 0.16s ease;
        }
        .source-card:hover {
            transform: translateY(-2px);
            border-color: var(--accent-cyan);
        }
        .source-domain {
            font-size: 0.68rem;
            font-weight: 700;
            color: var(--accent-cyan);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .source-title {
            font-size: 0.76rem;
            font-weight: 500;
            color: var(--text-primary);
            display: -webkit-box;
            -webkit-line-clamp: 2;
            -webkit-box-orient: vertical;
            overflow: hidden;
            line-height: 1.25;
        }

        /* Code Blocks */
        div[data-testid="stChatMessageContent"] pre,
        div[data-testid="stCodeBlock"] pre {
            background: var(--code-bg) !important;
            border: 1px solid var(--border-glow) !important;
            border-top: 2px solid var(--accent-cyan) !important;
            border-radius: 14px !important;
            padding: 16px 18px !important;
            margin: 12px 0 !important;
            font-family: 'JetBrains Mono', monospace !important;
            font-size: 0.88rem !important;
            line-height: 1.65 !important;
            color: var(--code-text) !important;
        }

        div[data-testid="stChatMessageContent"] :not(pre) > code {
            background: var(--inline-code-bg) !important;
            color: var(--inline-code-text) !important;
            border: 1px solid var(--border-glow) !important;
            border-radius: 7px !important;
            padding: 2px 7px !important;
            font-family: 'JetBrains Mono', monospace !important;
            font-size: 0.86em !important;
        }

        /* Sidebar */
        section[data-testid="stSidebar"] { background-color: var(--bg-surface-solid) !important;
            border-right: 1px solid var(--border-subtle) !important;
            backdrop-filter: blur(20px) !important;
            z-index: 150 !important;
        }
        section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
            display: flex;
            flex-direction: column;
            min-height: 92vh;
        }
        .sidebar-brand {
            display: flex;
            align-items: center;
            gap: 14px;
            padding: 10px 4px 18px 4px;
            border-bottom: 1px solid var(--border-subtle);
            margin-bottom: 16px;
        }
        .brand-core {
            width: 40px;
            height: 40px;
            border-radius: 12px;
            background: linear-gradient(135deg, var(--accent-cyan), var(--accent-violet));
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 0 18px color-mix(in srgb, var(--accent-cyan) 35%, transparent);
        }
        .brand-core::after {
            content: "💬";
            font-size: 19px;
        }
        .brand-text-title {
            font-size: 1.2rem;
            font-weight: 700;
            letter-spacing: 0.05em;
            background: var(--brand-grad);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .brand-text-sub {
            font-size: 0.7rem;
            color: var(--text-muted);
            letter-spacing: 0.08em;
            text-transform: uppercase;
            font-weight: 600;
        }
        .sidebar-section-label {
            margin-top: 18px;
            margin-bottom: 8px;
            font-size: 0.72rem;
            font-weight: 700;
            color: var(--text-muted);
            letter-spacing: 0.1em;
            text-transform: uppercase;
        }

        section[data-testid="stSidebar"] .stElementContainer:has(.stButton),
        section[data-testid="stSidebar"] .stButton,
        section[data-testid="stSidebar"] .stButton > button {
            width: 100% !important;
            max-width: 100% !important;
        }

        section[data-testid="stSidebar"] .st-key-new_chat button {
            background: linear-gradient(135deg, color-mix(in srgb, var(--accent-cyan) 20%, transparent) 0%, color-mix(in srgb, var(--accent-violet) 25%, transparent) 100%) !important;
            color: var(--text-primary) !important;
            border: 1px solid var(--border-glow) !important;
            border-radius: 14px !important;
            padding: 10px 14px !important;
            font-size: 0.9rem !important;
            font-weight: 600 !important;
            justify-content: flex-start !important;
            text-align: left !important;
        }

        section[data-testid="stSidebar"] [class*="st-key-thread_"] button {
            background: var(--bg-card) !important;
            color: var(--text-primary) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: 12px !important;
            padding: 9px 12px !important;
            margin-bottom: 4px !important;
            font-size: 0.86rem !important;
            font-weight: 500 !important;
            justify-content: flex-start !important;
            text-align: left !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            white-space: nowrap !important;
        }
        section[data-testid="stSidebar"] [class*="st-key-thread_"] button p {
            color: var(--text-primary) !important;
            margin: 0 !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            white-space: nowrap !important;
        }

        section[data-testid="stSidebar"] [class*="st-key-del_"] button {
            background: var(--bg-card) !important;
            color: var(--text-muted) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: 12px !important;
            padding: 9px 0 !important;
            min-height: 40px !important;
            margin-bottom: 4px !important;
        }
        section[data-testid="stSidebar"] [class*="st-key-del_"] button:hover {
            background: var(--danger-bg) !important; border-color: var(--danger-border) !important; color: var(--danger) !important;
        }

        section[data-testid="stSidebar"] .st-key-login_dock {
            margin-top: auto !important;
            padding-top: 14px;
            border-top: 1px solid var(--border-subtle);
        }
        section[data-testid="stSidebar"] .st-key-login_dock button {
            background: var(--bg-card) !important;
            color: var(--text-primary) !important;
            border: 1px solid var(--border-glow) !important;
            border-radius: 14px !important;
            font-weight: 600 !important;
        }

        /* Welcome Screen & Starter Chips */
        .empty-container {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            padding-top: calc(26vh - 110px);
            padding-bottom: 24px;
            animation: fadeIn 0.6s ease-out;
        }
        .orb-wrapper {
            position: relative;
            width: 88px;
            height: 88px;
            margin-bottom: 18px;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .orb-core {
            width: 54px;
            height: 54px;
            border-radius: 50%;
            background: radial-gradient(circle at 35% 35%, var(--accent-cyan) 0%, var(--accent-violet) 55%, var(--accent-gold) 95%);
            box-shadow: 0 0 42px color-mix(in srgb, var(--accent-cyan) 42%, transparent), inset 0 0 18px var(--orb-inner);
            animation: float 4s ease-in-out infinite;
        }
        .orb-ring {
            position: absolute;
            width: 84px;
            height: 84px;
            border-radius: 50%;
            border: 1.5px solid color-mix(in srgb, var(--accent-cyan) 35%, transparent); border-top-color: color-mix(in srgb, var(--accent-gold) 55%, transparent);
            animation: spin 12s linear infinite;
        }
        .welcome-heading {
            font-size: 2.25rem;
            font-weight: 700;
            margin: 0;
            color: var(--text-primary);
            letter-spacing: -0.02em;
        }
        .welcome-brand {
            background: var(--welcome-grad);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        [class*="st-key-starter_"] button {
            background: var(--bg-card) !important;
            color: var(--text-primary) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: 14px !important;
            padding: 10px 12px !important;
            font-size: 0.82rem !important;
            font-weight: 600 !important;
            transition: transform 0.16s ease, border-color 0.16s ease !important;
        }
        [class*="st-key-starter_"] button:hover {
            border-color: var(--accent-cyan) !important;
            transform: translateY(-2px);
        }

        /* Assistant Tag & Stage Pills */
        .ai-identity-tag {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            font-size: 0.75rem;
            font-weight: 600;
            color: var(--accent-cyan);
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 10px;
        }
        .status-dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background-color: var(--accent-cyan);
            box-shadow: 0 0 10px var(--accent-cyan);
        }

        /* Bottom Chat Input */
        div[data-testid="stBottom"],
        div[data-testid="stBottom"] > div,
        div[data-testid="stBottom"] > div > div,
        div[data-testid="stBottomBlockContainer"] {
            background: transparent !important;
            box-shadow: none !important;
            border: none !important;
            padding-top: 0 !important;
            padding-bottom: 0 !important;
            margin: 0 !important;
        }

        div[data-testid="stBottom"] {
            bottom: 38px !important;
            top: auto !important;
            z-index: 110 !important;
            transition: bottom 0.42s cubic-bezier(0.16, 1, 0.3, 1) !important;
        }

        [data-testid="stAppViewContainer"]:has(.empty-container) div[data-testid="stBottom"]:not(
            :has([data-testid="stFileUploaderFile"])
        ):not(
            :has([data-testid="stChatInputFileUploaderDropzone"] [data-testid="stFileUploaderFile"])
        ):not(
            :has(img)
        ) {
            bottom: calc(44vh - 134px) !important;
        }

        div[data-testid="stBottom"][data-stale="true"],
        div[data-testid="stBottom"] ~ div[data-testid="stBottom"] {
            display: none !important;
        }

        div[data-testid="stChatInput"] {
            max-width: 780px !important;
            width: 100% !important;
            margin: 0 auto !important;
            background: var(--bg-input) !important;
            border: 1px solid var(--border-glow) !important;
            border-radius: 28px !important;
            backdrop-filter: blur(24px) !important;
            box-shadow: var(--shadow-elev) !important;
            padding: 6px 12px !important;
            min-height: 50px !important;
        }
        div[data-testid="stChatInput"]:focus-within {
            border-color: var(--accent-cyan) !important;
        }
        div[data-testid="stChatInput"] > div {
            display: flex !important;
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            align-items: flex-end !important;
            background: transparent !important;
            border: none !important;
            gap: 6px !important;
            min-height: 40px !important;
            width: 100% !important;
        }
        div[data-testid="stChatInput"] > div:has([data-testid="stFileUploaderFile"]),
        div[data-testid="stChatInput"] > div:has(img) {
            flex-wrap: wrap !important;
            padding-top: 4px !important;
        }
        div[data-testid="stChatInput"] > div:has([data-testid="stFileUploaderFile"]) > div:has([data-testid="stFileUploaderFile"]),
        div[data-testid="stChatInput"] > div:has([data-testid="stFileUploaderFile"]) [data-testid="stFileUploaderFileList"],
        div[data-testid="stChatInput"] > div:has(img) > div:has(img) {
            order: -1 !important;
            flex: 0 0 100% !important;
            width: 100% !important;
            display: flex !important;
            flex-direction: row !important;
            gap: 10px !important;
            overflow-x: auto !important;
            padding: 4px 4px 8px 4px !important;
        }
        div[data-testid="stChatInput"] [data-testid="stFileUploaderFile"] {
            position: relative !important;
            flex: 0 0 auto !important;
            display: inline-flex !important;
            align-items: center !important;
            gap: 8px !important;
            min-width: 124px !important;
            max-width: 195px !important;
            height: 52px !important;
            padding: 6px 28px 6px 8px !important;
            background: var(--bg-card) !important;
            border: 1px solid var(--border-glow) !important;
            border-radius: 14px !important;
        }
        div[data-testid="stChatInput"] [data-testid="stFileUploaderFile"] img {
            width: 38px !important;
            height: 38px !important;
            object-fit: cover !important;
            border-radius: 8px !important;
        }
        div[data-testid="stChatInput"] textarea {
            flex: 1 1 0% !important;
            min-width: 140px !important;
            min-height: 40px !important;
            max-height: 220px !important;
            padding: 8px 46px 8px 6px !important;
            margin: 0 !important;
            background: transparent !important;
            color: var(--text-primary) !important;
            font-family: 'Plus Jakarta Sans', sans-serif !important;
            font-size: 0.98rem !important;
            line-height: 1.45 !important;
            resize: none !important;
        }
        div[data-testid="stChatInput"] textarea::placeholder {
            color: var(--text-muted) !important;
        }
        div[data-testid="stChatInput"] button:not([data-testid="stChatInputSubmitButton"]):not([data-testid="stFileUploaderDeleteBtn"]) {
            width: 34px !important;
            height: 34px !important;
            margin-bottom: 2px !important;
            background: transparent !important;
            color: var(--accent-cyan) !important;
            border: none !important;
            border-radius: 50% !important;
            flex-shrink: 0 !important;
        }
        div[data-testid="stChatInput"] button[data-testid="stChatInputSubmitButton"] {
            width: 34px !important;
            height: 34px !important;
            margin-bottom: 2px !important;
            background: linear-gradient(135deg, var(--accent-cyan), var(--accent-violet)) !important;
            color: var(--accent-ink) !important; border-radius: 50% !important; flex-shrink: 0 !important;
        }

        /* User Media Cards */
        .user-media-grid {
            display: flex !important;
            flex-wrap: wrap !important;
            justify-content: flex-end !important;
            gap: 8px !important;
            margin: 0 0 6px 0 !important;
        }
        .user-media-card {
            width: 112px;
            height: 112px;
            border-radius: 14px;
            overflow: hidden;
            border: 1px solid var(--border-glow);
        }
        .user-media-card img {
            width: 100%;
            height: 100%;
            object-fit: cover;
            display: block;
        }
        .user-doc-card {
            width: 112px;
            height: 112px;
            border-radius: 14px;
            padding: 10px;
            box-sizing: border-box;
            background: var(--bg-card);
            border: 1px solid var(--border-subtle);
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }
        .user-doc-ext {
            font-size: 0.72rem;
            font-weight: 700;
            color: var(--text-secondary);
        }
        .user-doc-name {
            font-size: 0.78rem;
            font-weight: 500;
            color: var(--text-primary);
            display: -webkit-box;
            -webkit-line-clamp: 2;
            -webkit-box-orient: vertical;
            overflow: hidden;
            word-break: break-word;
        }

        /* Stage Pills */
        .stage-pill {
            display: inline-flex;
            align-items: center;
            gap: 10px;
            padding: 8px 16px;
            margin-bottom: 12px;
            border-radius: 999px;
            border: 1px solid var(--border-glow);
            background: color-mix(in srgb, var(--accent-cyan) 10%, transparent); color: var(--accent-cyan);
            font-size: 0.82rem;
            font-weight: 600;
            position: relative;
            overflow: hidden;
        }
        .stage-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: currentColor;
            animation: pulseDot 1.2s ease-in-out infinite;
        }
        .stage-research { color: var(--accent-violet); border-color: var(--border-highlight); }
        .stage-image { color: var(--accent-gold); }


        /* ---- Theme-blending additions (all colours come from tokens) ---- */

        /* User bubble: everything inside uses the bubble ink colour (inline code used to be unreadable) */
        div[data-testid="stChatMessage"]:has(> div[data-testid="stChatMessageContent"][aria-label="Chat message from user"])
            [data-testid="stMarkdownContainer"] :is(p, li, a, strong, em, code) {
            color: var(--text-user-bubble) !important;
        }
        div[data-testid="stChatMessage"]:has(> div[data-testid="stChatMessageContent"][aria-label="Chat message from user"])
            :not(pre) > code {
            background: rgba(255, 255, 255, 0.18) !important;
            border-color: rgba(255, 255, 255, 0.3) !important;
        }

        /* Avatars */
        [data-testid="stChatMessageAvatarUser"],
        [data-testid="stChatMessageAvatarAssistant"] {
            background: var(--bg-card) !important;
            border: 1px solid var(--border-subtle) !important;
            color: var(--text-primary) !important;
        }

        /* Header and sidebar toggles (were native-coloured: invisible on Day with a dark base) */
        [data-testid="stToolbar"] *,
        [data-testid="stExpandSidebarButton"],
        [data-testid="stSidebarCollapseButton"] button {
            color: var(--text-secondary) !important;
        }

        /* Hover + keyboard focus for sidebar buttons (base rules use !important, which suppressed native hover) */
        section[data-testid="stSidebar"] .st-key-new_chat button:hover,
        section[data-testid="stSidebar"] .st-key-stop_btn button:hover,
        section[data-testid="stSidebar"] [class*="st-key-thread_"] button:hover,
        section[data-testid="stSidebar"] .st-key-login_dock button:hover {
            border-color: var(--accent-cyan) !important;
            background: color-mix(in srgb, var(--accent-cyan) 10%, var(--bg-card)) !important;
        }
        section[data-testid="stSidebar"] .st-key-stop_btn button {
            background: var(--danger-bg) !important;
            color: var(--danger) !important;
            border: 1px solid var(--danger-border) !important;
            border-radius: 14px !important;
            font-weight: 600 !important;
        }
        :is(button, a, textarea, input):focus-visible {
            outline: 2px solid var(--accent-cyan) !important;
            outline-offset: 2px;
        }

        /* Theme selector (radio) + guest note */
        section[data-testid="stSidebar"] [data-testid="stRadio"] label p { color: var(--text-secondary) !important; font-size: 0.82rem !important; }
        .sidebar-note {
            font-size: 0.76rem; line-height: 1.4; color: var(--text-muted);
            padding: 8px 10px; margin-bottom: 8px; border-radius: 10px;
            background: var(--bg-card); border: 1px solid var(--border-subtle);
        }

        /* Dialog (sign in), toast, inputs, tabs, buttons: rendered in portals outside the styled containers */
        div[role="dialog"], [data-testid="stToast"] {
            background: var(--bg-surface-solid) !important;
            color: var(--text-primary) !important;
            border: 1px solid var(--border-glow) !important;
            border-radius: 16px !important;
        }
        div[role="dialog"] :is(h1, h2, h3, label, p, span) { color: var(--text-primary) !important; }
        [data-baseweb="input"], [data-baseweb="base-input"], div[role="dialog"] input {
            background: var(--bg-input) !important;
            color: var(--text-primary) !important;
            border-color: var(--border-subtle) !important;
        }
        [data-baseweb="tab"] { color: var(--text-secondary) !important; }
        [data-baseweb="tab"][aria-selected="true"] { color: var(--accent-cyan) !important; }
        [data-baseweb="tab-highlight"] { background: var(--accent-cyan) !important; }
        [data-testid="stBaseButton-primary"] {
            background: linear-gradient(135deg, var(--accent-cyan), var(--accent-violet)) !important;
            color: var(--accent-ink) !important;
            border: none !important;
        }
        [data-testid="stDownloadButton"] button,
        [data-testid="stMain"] [data-testid="stBaseButton-secondary"] {
            background: var(--bg-card) !important;
            color: var(--text-primary) !important;
            border: 1px solid var(--border-glow) !important;
        }

        /* Markdown extras */
        [data-testid="stMarkdownContainer"] table { border-collapse: collapse; }
        [data-testid="stMarkdownContainer"] :is(th, td) { border: 1px solid var(--border-subtle) !important; padding: 6px 10px; }
        [data-testid="stMarkdownContainer"] th { background: var(--bg-card); }
        [data-testid="stMarkdownContainer"] blockquote { border-left: 3px solid var(--accent-cyan); color: var(--text-secondary); }
        [data-testid="stMarkdownContainer"] a { color: var(--accent-cyan); }
        [data-testid="stCaptionContainer"] { color: var(--text-muted) !important; }
        * { scrollbar-width: thin; scrollbar-color: var(--border-glow) transparent; }

        /* Classes that were used in Python but never styled */
        .ai-file-card {
            display: flex; gap: 10px; align-items: center; padding: 8px 12px; margin: 8px 0;
            background: var(--bg-card); border: 1px solid var(--border-subtle); border-radius: 12px; color: var(--text-primary);
        }
        .chip-size { color: var(--text-muted); font-size: 0.78rem; }
        .stage-web, .stage-think { color: var(--accent-cyan); }
        .stage-research { background: color-mix(in srgb, var(--accent-violet) 10%, transparent); }
        .stage-image {
            background: color-mix(in srgb, var(--accent-gold) 12%, transparent);
            border-color: color-mix(in srgb, var(--accent-gold) 40%, transparent);
        }

        @media (prefers-reduced-motion: reduce) {
            * { animation: none !important; transition: none !important; }
        }

        @keyframes fadeIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
        @keyframes float { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-8px); } }
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        @keyframes pulseDot { 0%, 100% { opacity: 0.45; transform: scale(0.85); } 50% { opacity: 1; transform: scale(1.15); } }
    """


def inject_custom_css(theme_name: str = "Default"):
    import streamlit as st  # imported lazily so the stylesheet can be unit-tested without Streamlit

    st.markdown(f"<style>{root_block(theme_name)}{STATIC_CSS}</style>", unsafe_allow_html=True)
