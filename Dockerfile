# Reproducible image for the REST service. The CLI needs none of this.
FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    SCREENING_PROVIDER=ollama \
    OLLAMA_BASE_URL=http://ollama:11434 \
    SCREENING_AUDIT_PATH=/data/screenings.db

# uv is pinned so the image resolves the same lockfile every build.
COPY --from=ghcr.io/astral-sh/uv:0.13.17 /uv /usr/local/bin/uv

WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src ./src

# --frozen installs exactly what uv.lock pins; the api extra adds fastapi+uvicorn.
RUN uv sync --frozen --no-dev --extra api

RUN mkdir -p /data
VOLUME ["/data"]
EXPOSE 8000

CMD ["uv", "run", "--no-dev", "uvicorn", "resume_screening.api:create_app", \
     "--factory", "--host", "0.0.0.0", "--port", "8000"]
