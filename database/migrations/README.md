# Migrations

Schema changes are currently applied in two places:

1. `database/schema/schema.sql` — the authoritative PostgreSQL + PostGIS schema
   (used by Docker init and any fresh environment).
2. `backend/app/models/` — the SQLAlchemy models used by the FastAPI
   application (`Base.metadata.create_all` provisions the prototype database).

Keep both in sync for now. Introduce Alembic here once schema iterations start:
`alembic init migrations`, configure `sqlalchemy.url` from `DATABASE_URL`,
and autogenerate revisions from `backend/app/models`.
