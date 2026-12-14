# Multimodal AI Chatbot

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://harshalpatelchatbot.streamlit.app/)

A multimodal AI chatbot built with **Streamlit**, **LangGraph** and **Cloudflare Workers AI**. It chats, reads documents, analyses images, generates images, searches the live web and runs deep research. A router picks the right tool for every message, so you just type what you want.

**Live demo:** https://harshalpatelchatbot.streamlit.app/

<img src="docs/screenshot.png" alt="Chatbot screenshot" width="600" />

---

## Features

| Feature | What it does |
|---|---|
| **Smart routing** | An LLM router sends each message to the right pipeline. |
| **Chat** | Conversation, coding, writing, maths and translation. |
| **Image to text** | Upload images and ask for a summary, description or text extraction. |
| **Document to text** | Upload PDF, DOCX or text files, then summarise them or ask questions. |
| **Image generation** | Create images from a text prompt with FLUX.1 schnell. |
| **Web search** | Answers with live results and clickable source cards. |
| **Deep research** | Multi-source investigation that produces a longer, cited report. |
| **Voice input** | Speak your question using the browser's speech recognition. |
| **Accounts and saved chats** | Sign up with email and password to save conversations. Guests can chat without saving. |
| **Stop button** | Interrupt a reply that is still generating. |
| **Three themes** | Default, Day and Night. |

---

## How it works

```mermaid
flowchart LR
    U["User<br/>text · voice · files"] --> UI["Streamlit UI<br/>app.py"]
    UI --> R{"LangGraph router<br/>main.py"}

    R -->|general question| T["Chat<br/>Qwen"]
    R -->|draw or create an image| I["Image generation<br/>FLUX.1 schnell"]
    R -->|needs live information| W["Web search<br/>Exa"]
    R -->|complex research| D["Deep research<br/>Exa"]
    R -->|image attached| IT["Image analysis<br/>Gemma vision"]
    R -->|document attached| DT["Document analysis<br/>PDF · DOCX · TXT"]

    T & I & W & D & IT & DT --> O["Streamed reply<br/>saved to chat history"]
```

---

## Tech stack

- **UI:** Streamlit with custom CSS and a custom voice component
- **Orchestration:** LangGraph, LangChain
- **Models:** Cloudflare Workers AI (text, vision and image)
- **Search and research:** Exa
- **Storage:** SQLite

---

## Run it locally

```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create `.streamlit/secrets.toml`:

```toml
CF_ACCOUNT_ID = "your-cloudflare-account-id"
CF_API_TOKEN  = "your-cloudflare-api-token"
EXA_API       = "your-exa-api-key"
```

Then start the app:

```bash
streamlit run app.py
```

Never commit your secrets file.

---

## Deploy on Streamlit Community Cloud

1. Push the repository to GitHub.
2. On [share.streamlit.io](https://share.streamlit.io), create a new app and choose `app.py` as the main file.
3. Open **Settings → Secrets** and paste the three keys above.
4. Deploy.

Streamlit Cloud's disk is temporary, so accounts and saved chats can reset when the app restarts.

---

## Author

Built by Harshal Patel.