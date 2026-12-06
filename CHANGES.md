# What changed (review item -> fix)

**Critical**
1. Test deleted the real DB -> tests use temp dirs (`CHATBOT_DATA_DIR`, patched `DB_FILE`).
2. Tests ran nothing -> 36 real tests in `tests/`; pytest and unittest both collect them.
3. Guests shared one history -> per-session random guest id; guest chats are never written to disk.
4. Pickle on load (RCE) -> JSON codec; one-off, opt-in migration script.
5. Account id leaked in errors -> `ProviderError` messages carry no URLs; users see generic text; logs redact ids/tokens.
6. Health check could not pass -> stdlib health check. 7. `.dockerignore`, non-root user, `/data` volume added.

**High**
8. Stop button now exists and works (worker thread + polling); interrupted turns are saved as "(Generation stopped)".
9. Only the active thread is re-serialised. 10. History trimmed to `MAX_HISTORY_CHARS`.
11. Image follow-ups: vision replies carry hidden `IMAGE_NOTES` re-attached to history; image bytes no longer enter checkpoints.
12. Deleting a chat purges its LangGraph checkpoints. 13. Dangling human turns are healed before each run.
14. Interrupted runs no longer lose state. 15. Voice input is not dropped during generation.
16. Router fallback guarded. 17. A corrupt thread no longer hides the others (and is logged).

**Medium**
18. Voice widget: single source (`index.html`). 19. MutationObserver coalesced/throttled.
20. Sidebar width tracked via `--sidebar-w`; never-matching `~ div` rules removed.
21. Helpers de-duplicated into `core/`; typo `text_to_deep_reserach` fixed. 22. Auth: 600k PBKDF2 (legacy upgraded on login),
    lockout after 5 failures, email validation, random user ids, generic messages.
23. Model ids configurable; lazy model construction; retries with backoff; MIME sniffed from bytes.
24. No-op image wrapper removed. 25. Only http(s) source links. 26. Theme selector is a radio and persists via `?theme=`.
27. Logging added. 28. README no longer claims production-ready.

**Theme audit**: all colours are tokens (`themes.py`); Day/Night/Default share one stylesheet. Fixed: toolbar/sidebar toggle icons,
sign-in dialog, toast, inputs, tabs, buttons, avatars, tables, scrollbars, user-bubble inline code, orb/brand/stage colours,
shadows, hover/focus states, opaque sidebar, veil, voice overlay, contrast (muted text, Day gold). `.streamlit/config.toml` sets the base theme.

## Not verified here (no Streamlit/LangGraph install, no network)
- Real browser rendering; native-widget selectors (`stBaseButton-*`, `stSegmentedControl`, dialog markup) vary by Streamlit version: check in DevTools.
- `exa.agent.runs.*` API, the default text model id, `checkpointer.delete_thread`, `update_state(as_node=...)`, and that `configurable.image_data_uris` is not copied into checkpoint metadata.
- Deep research polling itself is still blocking (Stop frees the UI immediately, but the background call finishes on its own).
