FROM python:3.12-slim

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

# Copy project files
COPY pyproject.toml uv.lock ./

# Install dependencies
RUN uv sync --frozen --no-install-project

# Copy application code
COPY src/ ./src/
COPY scripts/ ./scripts/
COPY alembic/ ./alembic/
COPY alembic.ini ./

# Install project
RUN uv sync --frozen

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "src.medlart_agent_phase1.main:app", "--host", "0.0.0.0", "--port", "8000"]
