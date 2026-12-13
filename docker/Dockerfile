FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_CREATE=false \
    PIP_NO_CACHE_DIR=1

WORKDIR /code

# Install SQLite3 CLI (libpq5 only needed if you use plain psycopg, not psycopg[binary])
RUN apt-get update \
    && apt-get install -y --no-install-recommends sqlite3 libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN pip install --no-cache-dir poetry==2.3.1

# Copy dependency files (README must sit next to pyproject.toml)
COPY code/pyproject.toml code/poetry.lock ./
COPY README.md ./

# Validate and install dependencies
RUN poetry check --lock \
    && poetry install --with dev --no-root --no-ansi \
    && rm -rf /root/.cache/pypoetry

# Verify dependencies
RUN python -c "import sqlalchemy; print('SQLAlchemy:', sqlalchemy.__version__)" \
    && python -c "from rich.console import Console; print('Rich: OK')" \
    && python -c "import click; print('Click: OK')" \
    && python -c "import psycopg; print('Psycopg: OK')"

# Copy source code
COPY code/ ./

CMD ["sleep", "infinity"]
