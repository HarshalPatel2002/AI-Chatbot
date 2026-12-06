FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    CHATBOT_DATA_DIR=/data \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

WORKDIR /app

# Non-root user; /data holds the SQLite databases and must be a mounted volume in production.
RUN useradd --create-home --uid 10001 app && mkdir /data && chown app:app /data

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY --chown=app:app . .
USER app
VOLUME ["/data"]
EXPOSE 8501

# python:slim has no curl, so the health check uses the standard library.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=4)"

CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
