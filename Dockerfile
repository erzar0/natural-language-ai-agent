FROM python:3.14-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install uv package manager
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Copy dependency specifications and lockfile
COPY pyproject.toml uv.lock ./

# Install python dependencies without the dev group, but with optional extras
RUN uv sync --no-dev --no-install-project --all-extras

# Copy application source code
COPY src/ ./src
COPY README.md ./

# Expose port and run Streamlit
EXPOSE 8080
ENV PORT=8080

CMD ["uv", "run", "streamlit", "run", "src/ai_agent/app.py", "--server.port=8080", "--server.address=0.0.0.0"]
