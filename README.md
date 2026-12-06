# Multimodal AI Chatbot (Streamlit + LangGraph + Cloudflare Workers AI)

Text chat, document Q&A, image understanding, image generation, live web search and deep research, with accounts,
saved conversations, three themes (Default / Day / Night) and browser voice input.

## Run locally
```bash
pip install -r requirements.txt            # or requirements-dev.txt to run the tests
cp .env.example .env                       # or use .streamlit/secrets.toml (see secrets.toml.example)
streamlit run app.py
```
Pin exact versions for reproducible builds: `pip freeze > requirements.lock` (or `uv pip compile`) on a machine where the app runs.

## Run with Docker
```bash
docker compose up --build                  # reads secrets from .env, stores databases in the chatbot-data volume
```
Single replica only (SQLite + per-session state).

## Tests
```bash
python -m unittest discover -s tests -t .  # or: pytest
```
Tests use a temporary data directory; they never touch real databases.
`tests/test_app_smoke.py` runs `app.py` against stubbed Streamlit/LangGraph, so it catches wiring errors but is no
substitute for trying the app in a browser.

## Layout
- `main.py` router + graph, `models.py` Cloudflare clients, `subgraph/*` one pipeline per capability
- `core/*` pure, unit-tested helpers (text, routing, media, errors, logging, paths)
- `chat_storage/storage_service.py` accounts + JSON history; `scripts/migrate_pickle_history.py` for old databases
- `ui/styles/themes.py` the only place colours are defined; `ui/styles/custom_css.py` uses `var(--token)` only
- `ui/voice_mic_component/index.html` the only copy of the voice widget

## Configuration
| Variable | Purpose |
|---|---|
| `CF_ACCOUNT_ID`, `CF_API_TOKEN`, `EXA_API` | credentials (env or `st.secrets`) |
| `CF_TEXT_MODEL`, `CF_VISION_MODEL`, `CF_IMAGE_MODEL` | override model ids without code changes |
| `CHATBOT_DATA_DIR` | where SQLite files live (`/data` in Docker) |
| `MAX_HISTORY_CHARS` | context budget sent to the text model (default 120000) |
| `LOG_LEVEL` | logging verbosity |

## Upgrading an existing install
Old conversations were pickled. Runtime no longer loads pickle. To keep them:
`python scripts/migrate_pickle_history.py --i-trust-this-database path/to/chatbot.db` (only on a database you created).
Existing passwords keep working and are re-hashed with the stronger setting on next login.
