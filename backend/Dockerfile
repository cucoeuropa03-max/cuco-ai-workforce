# CUCO AI Workforce — backend (FastAPI + SQLAlchemy + Alembic)
# Build context: repository root. Kept SQLite-first; switch to PostgreSQL by
# setting DATABASE_URL and adding a driver to requirements.txt.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# The project-root layout is preserved (config.py resolves PROJECT_ROOT -> /app),
# so data lands in /app/data and logs in /app/logs — both volume-mounted.
WORKDIR /app/backend

# Install dependencies first to leverage layer caching.
COPY backend/requirements.txt ./
RUN pip install -r requirements.txt

# Copy the application source.
COPY backend/ .

# Copy the knowledge configuration (read at runtime by the services).
COPY knowledge/ /app/knowledge/

EXPOSE 8000

# Apply migrations, then start the API server.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
