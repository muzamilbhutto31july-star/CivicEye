# CivicEye

Intelligent public problem reporting and resolution platform. Pilot location:
Shikarpur, Sindh, Pakistan.

Citizens report public infrastructure problems (roads, drainage, garbage, water
supply, streetlights, manholes, public property). Organizations verify, assign
and resolve them. Advisory AI suggests categories, duplicate reports and
severity; people make the final decisions.

## Repository layout

```text
frontend/    Next.js + TypeScript citizen portal, organization and admin dashboards
backend/     FastAPI application (auth, complaints, workflow, analytics, admin)
ai/          Advisory AI modules: classification, duplicate detection, severity, hotspots
database/    PostgreSQL + PostGIS schema and reference seed data
docs/        Design documents (original .docx files) plus API and setup guides
deployment/  Docker Compose stack and Dockerfiles
storage/     Uploaded complaint images (development)
```

## Quick start

- With Docker: `docker compose -f deployment/docker/docker-compose.yml up --build`
- Manual setup, tests and demo accounts: see `docs/SETUP.md`.
- API reference: `docs/API.md`.

## Core concepts

- **Complaint vs. incident:** every citizen report is preserved as its own
  complaint; multiple complaints describing the same real-world problem can be
  grouped under one incident after human confirmation.
- **Advisory AI:** classification, duplicate detection and severity outputs are
  stored in `ai_analysis` with model versions and confidence values. They never
  auto-reject or auto-verify anything.
- **Organization isolation:** staff and organization administrators only access
  complaints inside their organization (plus the pilot intake queue described in
  `docs/API.md`).
- **Status workflow:** SUBMITTED → UNDER_REVIEW → VERIFIED → ASSIGNED →
  IN_PROGRESS → RESOLVED → CLOSED, with REJECTED/REOPENED branches, enforced
  with role rules in `backend/app/services/workflow.py`.

## Current status

Implemented: authentication with bcrypt + JWT, role-based access, complaint
submission with reference numbers and map locations, the full status workflow,
assignment to departments, incident grouping, advisory duplicate detection,
keyword classification, rule-based severity, hotspot grid clustering,
notifications, citizen feedback and reopen, analytics summaries, super-admin
tools (users, organizations, categories, audit logs), image upload with
validation, the citizen portal, public map, organization dashboard and admin
dashboard, plus an integration test suite covering the complaint lifecycle.

Planned next: sentence-transformer and image models behind the same AI service
interfaces, Alembic migrations, Celery/Redis background jobs, PDF/CSV exports,
email notifications, subscription enforcement.
