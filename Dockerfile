FROM python:3.11-slim

RUN useradd --create-home app
WORKDIR /app
RUN chown app /app

COPY requirements.txt .
RUN pip install --no-cache-dir --timeout 120 --retries 10 -r requirements.txt

USER app
ENV HF_HOME=/app/.cache/huggingface \
    MALLOC_ARENA_MAX=2 \
    PYTHONUNBUFFERED=1

COPY --chown=app backend backend
COPY --chown=app data data
RUN python -m backend.prepare

# The model is already in the image, so never contact Hugging Face at runtime
ENV HF_HUB_OFFLINE=1
CMD ["sh", "-c", "exec uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
