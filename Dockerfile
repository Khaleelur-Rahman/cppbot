FROM python:3.11-slim

WORKDIR /app

# Install build tools, then clean up in the same layer to keep image small
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# --- Dependency installation (separate layer for Docker cache efficiency) ---
# Copy only the build manifest first so deps are only reinstalled when
# pyproject.toml changes, not on every source code edit.
COPY pyproject.toml ./
# Stub package so hatchling can resolve the package during install
RUN mkdir -p app && touch app/__init__.py
RUN pip install --no-cache-dir .

# --- Application source ---
COPY app/ ./app/

# --- Runtime setup ---
RUN mkdir -p /app/data

# Run as a non-root user (principle of least privilege)
RUN useradd --no-create-home --shell /bin/false botuser \
    && chown -R botuser:botuser /app
USER botuser

# Environment defaults — all can be overridden at runtime via -e or env_file.
# OLLAMA_BASE_URL examples:
#   Linux host (extra_hosts):  http://host.docker.internal:11434
#   Linux host (bridge IP):    http://172.17.0.1:11434
#   Same compose network:      http://ollama:11434
ENV DB_PATH=/app/data/bot.db \
    LOG_DIR=/app/data \
    LOG_LEVEL=INFO \
    DRY_RUN=false \
    OLLAMA_TIMEOUT=300 \
    OLLAMA_BASE_URL=http://localhost:11434

VOLUME ["/app/data"]

# Health check: probe Ollama to confirm the bot's core dependency is alive.
# Uses Python stdlib only — no curl/wget needed in the image.
HEALTHCHECK --interval=60s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "\
import urllib.request, os, sys; \
url = os.environ.get('OLLAMA_BASE_URL','http://localhost:11434') + '/api/tags'; \
urllib.request.urlopen(url, timeout=8); sys.exit(0)" || exit 1

CMD ["python", "-m", "app.main"]
