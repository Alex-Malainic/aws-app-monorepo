# Use Python 3.12 slim image for smaller size
FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Install uv (pinned version for reproducible builds)
COPY --from=ghcr.io/astral-sh/uv:0.4.30 /uv /usr/local/bin/uv

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install dependencies using uv with locked versions
RUN uv sync --frozen --no-install-project --no-dev

# Copy application code
COPY app/ ./app/

# Expose port 8000
EXPOSE 8000

# Set environment to use the virtual environment
ENV PATH="/app/.venv/bin:$PATH"

# Run uvicorn server
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
