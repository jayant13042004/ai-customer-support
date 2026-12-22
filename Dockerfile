FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim
WORKDIR /srv
COPY pyproject.toml uv.lock ./
ARG GROUP=--no-dev
RUN uv sync --frozen $GROUP
ENV PATH="/srv/.venv/bin:$PATH" PYTHONPATH=/srv/backend
COPY backend backend
COPY migrations migrations
COPY alembic.ini ./
CMD ["sh","-c","alembic upgrade head && python -m app.retrieval && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
