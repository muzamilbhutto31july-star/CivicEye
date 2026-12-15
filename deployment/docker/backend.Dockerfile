FROM python:3.12-slim

WORKDIR /app

# sqlite3 CLI is handy for debugging the prototype database.
RUN apt-get update && apt-get install -y --no-install-recommends sqlite3 curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt psycopg[binary]

COPY backend /app/backend
COPY ai /app/ai
COPY storage /app/storage

WORKDIR /app/backend
ENV PYTHONPATH=/app:/app/backend
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
