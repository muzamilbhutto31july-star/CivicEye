# Running CivicEye locally

## Option A: Docker (any machine with Docker)

```bash
docker compose -f deployment/docker/docker-compose.yml up --build
```

- Frontend: http://localhost:3000
- Backend: http://localhost:8000 (docs at /docs)
- Database: PostgreSQL 16 + PostGIS, schema and seed applied automatically.

## Option B: manual (this repository layout)

### Backend

```bash
# Debian/Ubuntu note: pip needs --break-system-packages outside a venv
python3 -m pip install --user --break-system-packages -r backend/requirements.txt

cd backend
cp .env.example .env
PYTHONPATH=..:. uvicorn app.main:app --reload --port 8000
```

The default `.env` uses a local SQLite file so the prototype runs without a
database server. For PostgreSQL + PostGIS, apply `database/schema/schema.sql`
and `database/seed/seed.sql`, then set `DATABASE_URL=postgresql+psycopg://...`.

Run tests:

```bash
cd backend && PYTHONPATH=..:. python3 -m pytest
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_URL` if the backend is not on `http://localhost:8000`.

## Demo accounts (created when `CIVICEYE_SEED_DEMO=1`)

| Role | Email | Password |
|---|---|---|
| Citizen | citizen@civiceyedemo.com | Citizen@123 |
| Organization admin | orgadmin@civiceyedemo.com | Org@123 |
| Department staff | staff@civiceyedemo.com | Staff@123 |
| Super admin | admin@civiceyedemo.com | Admin@123 |

## Performance testing

Run a 60-second headless load test simulating 100 concurrent users (SRS NFR-04):

```bash
pip install --user --break-system-packages locust
cd backend
~/.local/bin/locust -f tests/locustfile.py --host http://localhost:8000 \
    --headless -u 100 -r 10 --run-time 60s \
    --html tests/perf_report.html --csv tests/perf_report
```

Or open the interactive UI at http://localhost:8089:

```bash
~/.local/bin/locust -f tests/locustfile.py --host http://localhost:8000
```

SRS targets validated: NFR-01 (pages < 3s), NFR-02 (API < 2s), NFR-04 (100 users).

## Enable real email delivery (FR-43 to FR-47)

Copy `backend/.env.example` to `backend/.env` and fill in the SMTP block.
Gmail app passwords and Mailtrap sandbox credentials are both supported.
Leave `SMTP_HOST` empty to stay in dev-mode (tokens printed to console + in-app notifications).

## Enable sentence-transformer AI (FR-17 to FR-19)

```bash
pip install --user --break-system-packages sentence-transformers
```

The `all-MiniLM-L6-v2` model (22 MB) downloads automatically on first use.
Duplicate detection and classification switch to semantic mode silently.
