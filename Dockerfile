
# Start with Python 3.14.
FROM python:3.14-slim

# Keep Python output immediate and avoid unnecessary bytecode files.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install the same uv version used in the development environment.
RUN pip install --no-cache-dir uv==0.13.5

# Copy dependency definitions first for better Docker build caching.
COPY pyproject.toml uv.lock .python-version ./

# Install production dependencies without development tools.
RUN uv sync --frozen --no-dev --no-install-project

# Copy the application and its runtime resources.
COPY app/ ./app/
COPY frontend/ ./frontend/
COPY database/ ./database/
COPY scripts/ ./scripts/
COPY data/ ./data/

# Run as a non-root user for better container security.
RUN useradd --create-home --shell /usr/sbin/nologin appuser \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

# Run FastAPI without development auto-reload inside the container.
CMD ["/app/.venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
