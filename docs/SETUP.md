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
