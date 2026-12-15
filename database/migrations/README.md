# Migrations

Alembic is wired up and lives under `backend/alembic/`:

- `backend/alembic.ini` — configuration; `sqlalchemy.url` defaults to a scratch
  SQLite file and is overridden by the `DATABASE_URL` environment variable.
- `backend/alembic/env.py` — imports `app.core.db.Base` and every model in
  `app.models`, so autogenerate sees the full schema.
- `backend/alembic/versions/` — revision files; a baseline revision covering all
  current tables already exists.

Workflow from `backend/`:

```bash
# apply the schema to the configured database
DATABASE_URL=postgresql+psycopg://user:pass@host:5432/civiceye alembic upgrade head

# after changing backend/app/models, create a new revision
DATABASE_URL=postgresql+psycopg://user:pass@host:5432/civiceye alembic revision --autogenerate -m "describe change"
```

`database/schema/schema.sql` remains the authoritative PostgreSQL + PostGIS
schema (it contains the PostGIS geography column, the coordinate trigger and the
GIST index, which Alembic's portable baseline does not include). For a fresh
PostGIS environment use the SQL script; use Alembic for subsequent incremental
changes to the ORM-managed tables.
