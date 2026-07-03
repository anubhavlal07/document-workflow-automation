# Minimal image for the Anthrasync app (API + dashboard + CLI).
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_LINK_MODE=copy

RUN pip install --no-cache-dir uv

WORKDIR /app

# Install dependencies first (better layer caching).
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN uv sync --frozen --no-dev

# App source, samples, prompts, migrations.
COPY . .

EXPOSE 8000
CMD ["uv", "run", "anthrasync", "serve", "--host", "0.0.0.0", "--port", "8000"]
