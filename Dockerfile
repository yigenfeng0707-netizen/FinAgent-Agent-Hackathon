FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/src

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl fonts-noto-cjk fontconfig && \
    fc-cache -fv && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
RUN pip install --upgrade pip && \
    pip install hatchling && \
    pip install \
      "fastapi>=0.115.0" \
      "uvicorn[standard]>=0.32.0" \
      "pydantic>=2.9.0" \
      "pydantic-settings>=2.6.0" \
      "httpx>=0.27.0" \
      "httpx-retries>=0.0.4" \
      "openai>=1.54.0" \
      "langgraph>=0.2.50" \
      "langchain-core>=0.3.20" \
      "langchain-openai>=0.2.10" \
      "tenacity>=9.0.0" \
      "pypdf>=5.1.0" \
      "pdfplumber>=0.11.4" \
      "beautifulsoup4>=4.12.3" \
      "lxml>=5.3.0" \
      "numpy>=2.1.0" \
      "pandas>=2.2.3" \
      "python-multipart>=0.0.12" \
      "sse-starlette>=2.1.3" \
      "orjson>=3.10.11" \
      "loguru>=0.7.2" \
      "tiktoken>=0.8.0" \
      "python-docx>=1.1.2" \
      "matplotlib>=3.9.0"

COPY src ./src
COPY assets ./assets
RUN mkdir -p data

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD curl -fsS http://localhost:8000/health || exit 1

CMD ["uvicorn", "finagent.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
