# ---- Stage 1: install dependencies into a virtual environment
FROM python:3.12-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# ---- Stage 2: small runtime image with only what the app needs
FROM python:3.12-slim
# Links the image in GitHub Container Registry to this repository
LABEL org.opencontainers.image.source="https://github.com/ravzacitil/esof401-final-project" \
      org.opencontainers.image.description="ESOF401 To-Do API - Ravza Çitil (20222022441) & Hilal Temel (20222022419)"
WORKDIR /app
# Run as a non-root user (good security practice)
RUN useradd --create-home appuser
COPY --from=builder /opt/venv /opt/venv
COPY app/ ./app/
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1
USER appuser
EXPOSE 8000
# Docker marks the container "unhealthy" if /health stops answering
HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
