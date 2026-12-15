# CivicEye

**Intelligent Public Problem Reporting and Resolution Platform**

CivicEye is a web application through which citizens report public infrastructure
problems — damaged roads, garbage accumulation, water leakage, blocked drainage,
streetlight failures, open manholes, damaged public property — and the
organizations responsible for those services verify, assign and resolve them.
Advisory AI suggests a complaint category, detects duplicate reports of the same
real-world problem, and recommends a severity level. People always make the
final decisions.

- **Pilot location:** Shikarpur, Sindh, Pakistan
- **Frontend:** Next.js 15 + TypeScript + Tailwind CSS, OpenStreetMap/Leaflet maps
- **Backend:** Python FastAPI + SQLAlchemy
- **Database:** PostgreSQL 16 + PostGIS (SQLite for the zero-setup development mode)
- **AI:** rule-based advisory modules with stable interfaces (`ai/` package)
- **Deployment:** Docker Compose (PostGIS + backend + frontend)

---

## Table of contents

1. [What is included](#what-is-included)
2. [Requirements](#requirements)
3. [Quick start with Docker](#quick-start-with-docker)
4. [Running without Docker](#running-without-docker)
5. [Demo accounts](#demo-accounts)
6. [A guided walkthrough](#a-guided-walkthrough)
7. [Running the tests](#running-the-tests)
8. [Configuration reference](#configuration-reference)
9. [Project structure](#project-structure)
10. [How the system works](#how-the-system-works)
11. [Troubleshooting](#troubleshooting)

---

## What is included

| Area | Implemented |
|---|---|
| Authentication | Registration, login, bcrypt password hashing, JWT sessions, role-based access for Citizen / Organization Admin / Department Staff / Super Admin, email verification and password recovery (dev-mode token delivery until SMTP is configured) |
| Complaints | Submission with reference numbers (`CE-2026-00001`), categories, map location, image upload with MIME and size validation, citizen editing while Submitted, complaint withdrawal, status history, notifications |
| Workflow | Submitted → Under Review → Verified → Assigned → In Progress → Resolved → Closed, plus Rejected, Reopened and Withdrawn branches, with per-transition role rules |
| Organizations | Registration with approval, departments, complaint assignment, intake queue, staff management with subscription user limits |
| Incidents | Multiple complaints about one real-world problem grouped under a single incident after human confirmation |
| AI (advisory) | Keyword classification with confidence, duplicate detection combining text similarity + geographic distance + category + recency, rule-based severity, hotspot clustering |
| Analytics | Role-aware statistics, category rankings, geographic hotspots, average citizen rating, CSV export of complaints |
| Administration | User management, organization approval/suspension, category management, audit logs |
| Citizen closure loop | Feedback rating after resolution, reopen request when a problem persists, resolution-evidence photographs |
| Testing | Integration test suite covering lifecycle, verification, reset, notes, withdrawal, exports and plan limits |
| Deployment | Dockerfiles + Compose stack with PostGIS, schema and seed applied automatically; Alembic baseline migration included |

Not yet implemented: SMTP email delivery (tokens surface in notifications and
dev-mode API responses until then), sentence-transformer and image models behind
the AI interfaces, PDF export, Celery background jobs, SMS notifications.

---

## Requirements

### For the Docker route

- Docker Engine 24+ with the Compose plugin (`docker compose version` works).
- Ports 3000, 5432 and 8000 free.
- Roughly 2 GB of free disk for images.

### For the manual route

| Tool | Version used | Check with |
|---|---|---|
| Node.js | 22.x | `node --version` |
| npm | 10.x | `npm --version` |
| Python | 3.12+ (tested on 3.14) | `python3 --version` |
| pip | any recent | `python3 -m pip -V` |
| PostgreSQL + PostGIS | 16 / 3.4 | only if you skip the SQLite development mode |

Debian/Ubuntu note: system Python is PEP 668 managed, so pip installs outside a
virtual environment need `--break-system-packages`, which is what the commands
below use.

---

## Quick start with Docker

One command starts the database (PostgreSQL + PostGIS with schema and seed
applied), the backend and the frontend:

```bash
cd CivicEye
docker compose -f deployment/docker/docker-compose.yml up --build
```

First start builds the images (a few minutes). Wait until the backend log shows
`Application startup complete`, then open:

| Service | URL |
|---|---|
| CivicEye website | http://localhost:3000 |
| Backend API | http://localhost:8000/api/health |
| Interactive API docs | http://localhost:8000/docs |

Useful lifecycle commands:

```bash
# stop and keep data
docker compose -f deployment/docker/docker-compose.yml down

# stop and wipe the database volume (fresh start)
docker compose -f deployment/docker/docker-compose.yml down -v

# follow logs of one service
docker compose -f deployment/docker/docker-compose.yml logs -f backend
```

The Compose stack sets a placeholder `JWT_SECRET`. Change it before showing the
system to anyone outside your development machine.

---

## Running without Docker

Two terminals are needed: one for the backend, one for the frontend.

### 1. Backend (FastAPI)

```bash
# from the repository root
python3 -m pip install --user --break-system-packages -r backend/requirements.txt

cp backend/.env.example backend/.env

cd backend
PYTHONPATH=..:. python3 -m uvicorn app.main:app --reload --port 8000
```

What happens on first start:

- Tables are created automatically (`CIVICEYE_AUTO_CREATE=1`).
- Reference data (roles, the eight SRS categories, subscription plans) is seeded.
- Demo accounts are created (`CIVICEYE_SEED_DEMO=1`).
- With the default `.env`, the database is the local file `backend/civiceye-dev.db`,
  so no database server is needed. The file is git-ignored.

Verify the backend:

```bash
curl http://localhost:8000/api/health
# {"status":"ok","app":"CivicEye API","version":"0.1.0"}
```

### 2. Frontend (Next.js)

In a second terminal:

```bash
cd CivicEye/frontend
npm install
npm run dev
```

Open http://localhost:3000. The frontend calls the backend at
`http://localhost:8000` by default; change it with `NEXT_PUBLIC_API_URL` (see
[Configuration reference](#configuration-reference)).

### 3. Optional: PostgreSQL + PostGIS instead of SQLite

The SQLite mode exists so the project runs anywhere with zero setup. For the
real schema, including the PostGIS geography column, the trigger and the
spatial indexes:

```bash
# create the database (any Postgres server with PostGIS available)
createdb civiceye
psql -d civiceye -f database/schema/schema.sql
psql -d civiceye -f database/seed/seed.sql
```

Then edit `backend/.env`:

```env
DATABASE_URL=postgresql+psycopg://<user>:<password>@<host>:5432/civiceye
```

and install the driver used by that URL:

```bash
python3 -m pip install --user --break-system-packages "psycopg[binary]"
```

Restart the backend. Spatial hotspot queries can then also use the
`nearby_complaints(lat, lon, radius_m)` SQL function declared in the schema.

---

## Demo accounts

Created automatically when `CIVICEYE_SEED_DEMO=1` (default in development and
in the Compose stack). Passwords are examples only — change them for any real
deployment.

| Role | Email | Password |
|---|---|---|
| Citizen | `citizen@civiceyedemo.com` | `Citizen@123` |
| Organization admin | `orgadmin@civiceyedemo.com` | `Org@123` |
| Department staff | `staff@civiceyedemo.com` | `Staff@123` |
| Super admin | `admin@civiceyedemo.com` | `Admin@123` |

---

## A guided walkthrough

Use this to demonstrate the system end to end.

1. **Public map (no login).** Open http://localhost:3000/map. Reported problems
   appear as markers colored by status around Shikarpur. Filter by status or
   category. No personal information is ever shown on the public map.
2. **Citizen reports a problem.** Sign in as the citizen, open
   **Report a Problem**, fill the title and description, pick a category,
   optionally tick *Use my current location*, click the map to pin the exact
   spot, and submit. The confirmation shows the reference number and an AI
   panel with the suggested category, its confidence and the recommended
   severity. A notification about the submission appears on the dashboard.
3. **Citizen tracks progress.** Open **My Complaints** and a complaint's detail
   page: description, map position, AI advisory panel, possible duplicate
   reports, and the full status timeline.
4. **Organization admin verifies and assigns.** Sign in as the org admin. The
   dashboard's intake queue lists unverified reports. Open one, add remarks,
   use the status buttons (Under Review → Verified), choose a department and
   click **Assign complaint**. When a duplicate suggestion is shown, use
   **Group under the same incident** to group the reports into one incident.
   Departments can be created from the same dashboard.
5. **Department staff resolves.** Sign in as staff, open the assigned complaint,
   mark it In Progress and then Resolved, with remarks stored in the history.
6. **Citizen closes the loop.** Back as the citizen, open the resolved
   complaint: submit a rating and comment, or click **The problem still exists,
   reopen this complaint**, which moves the complaint to Reopened for staff.
7. **Super admin runs the platform.** Sign in as the super admin: platform
   counters, user suspend/reactivate, organization approve/suspend, adding
   complaint categories, and the audit trail of administrative actions.

---

## Running the tests

The suite exercises registration/login, reference data, the complete complaint
lifecycle across citizen, org admin and staff, duplicate detection, incident
grouping, feedback and reopen, permission denials, public-map privacy, analytics,
notifications and admin/audit endpoints. It uses a throwaway SQLite database at
`/tmp/civiceye-test.db`.

```bash
cd CivicEye/backend
PYTHONPATH=..:. python3 -m pytest
```

Expected result: all tests pass. To type-check and production-build the
frontend:

```bash
cd CivicEye/frontend
npm run build
```

---

## Configuration reference

Backend reads `backend/.env` (copy from `backend/.env.example`). Frontend reads
environment variables at build/dev start.

| Variable | Used by | Default | Meaning |
|---|---|---|---|
| `DATABASE_URL` | backend | `sqlite:///./civiceye-dev.db` | SQLite file or `postgresql+psycopg://…` for PostGIS |
| `JWT_SECRET` | backend | placeholder | Signing key for session tokens — set a long random value |
| `JWT_ALGORITHM` | backend | `HS256` | Token algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | backend | `480` | Session lifetime |
| `CORS_ORIGINS` | backend | `["http://localhost:3000"]` | Allowed browser origins |
| `CIVICEYE_AUTO_CREATE` | backend | `1` | Create tables at startup (dev convenience) |
| `CIVICEYE_SEED_DEMO` | backend | `1` | Create demo accounts and reference data |
| `NEXT_PUBLIC_API_URL` | frontend | `http://localhost:8000` | Backend base URL |
| `UPLOAD_DIR` | backend | `../storage/complaint_images` | Where complaint images are written |
| `MAX_IMAGE_BYTES` / allowed types | backend settings | 5 MB, JPEG/PNG/WebP | Upload validation limits |

To generate a strong JWT secret:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

---

## Project structure

```text
CivicEye/
├── frontend/                 Next.js application
│   ├── app/                  Routes: landing, login, register, dashboard,
│   │                         report, complaints + detail, map, org, admin
│   ├── components/           Navbar, map canvas, status badges, stat cards,
│   │                         timeline, AI panel, duplicate panel
│   └── lib/                  API client, auth context, shared types
├── backend/
│   ├── app/
│   │   ├── api/              Routers: auth, complaints, organizations,
│   │   │                     analytics, notifications, admin, meta
│   │   ├── core/             Config, database, security (bcrypt/JWT), deps,
│   │   │                     seeding, paths
│   │   ├── models/           SQLAlchemy models mirroring the SQL schema
│   │   ├── schemas/          Pydantic request/response models
│   │   ├── services/         Complaint lifecycle, workflow rules, analytics,
│   │   │                     audit helper, AI bridge
│   │   ├── middleware/       (reserved) and repositories/ (reserved)
│   │   └── main.py           App assembly, CORS, static media, seeding
│   ├── tests/                Integration test suite
│   ├── pytest.ini, requirements.txt, .env.example
├── ai/                       Advisory AI package
│   ├── classification/       Keyword classifier with confidence
│   ├── duplicate_detection/  Text + geography + recency duplicate scorer
│   ├── severity/             Rule-based severity estimator
│   ├── hotspot_analysis/     Grid-clustering hotspot detection
│   └── evaluation/            Dataset/metric plans for real models
├── database/
│   ├── schema/schema.sql     Authoritative PostgreSQL + PostGIS schema
│   ├── seed/seed.sql         Roles, categories, subscription plans
│   └── migrations/           Alembic adoption notes
├── deployment/docker/        docker-compose.yml and Dockerfiles
├── storage/                  Uploaded complaint images (git-ignored contents)
├── docs/                     API.md, SETUP.md, original design .docx files
└── README.md
```

---

## How the system works

### Complaints versus incidents

Every citizen report is preserved as its own **complaint** record with its own
reference number and history. When several complaints describe the same
real-world problem, an organization administrator groups them under one
**incident**. Nothing is merged or deleted; the organization resolves the
incident while each citizen keeps individual tracking.

### AI is advisory

Classification, duplicate detection and severity outputs are computed by the
modules in `ai/`, stored in the `ai_analysis` table with a model version, a
confidence value and a human-readable explanation, and displayed to staff and
citizens as suggestions. No complaint is ever auto-rejected, auto-verified or
auto-grouped by the AI. When real sentence-transformer or image models are
added behind the same interfaces, the behavior of the platform does not change.

### Status workflow and permissions

Valid transitions and the roles allowed to perform them live in
`backend/app/services/workflow.py`:

```text
SUBMITTED → UNDER_REVIEW → VERIFIED → ASSIGNED → IN_PROGRESS → RESOLVED → CLOSED
                     ↘ REJECTED              ↗ RESOLVED → REOPENED → ASSIGNED/IN_PROGRESS
```

Citizens can only reopen their own resolved complaints; staff can only act on
complaints inside their organization; the super admin can act anywhere.

### Organization isolation

Staff and organization administrators see only complaints belonging to their
organization, plus the pilot **intake queue**: complaints that are still
Submitted, Under Review or Verified and not yet linked to an organization,
because verification has to happen before assignment can attach the complaint
to the organization.

### Location and privacy

The public map endpoint returns only reference number, title, category,
status and coordinates — never names, emails or phone numbers. Uploaded images
are validated for type and size before being written to `storage/`.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| Frontend shows network/API errors | Backend not running or unreachable. Check `http://localhost:8000/api/health` and `NEXT_PUBLIC_API_URL`. |
| Backend fails with `Address already in use` | Another process owns port 8000. `pkill -f "uvicorn app.main:app"` and start again. |
| `pip: externally-managed-environment` | Use the commands as written, including `--break-system-packages`, or create a venv with `python3 -m venv` if your distribution provides `python3-venv`. |
| Login fails with demo accounts | Seeding only runs when `CIVICEYE_SEED_DEMO=1` and the database is fresh. Delete `backend/civiceye-dev.db` and restart the backend. |
| Map tiles do not load | OpenStreetMap tiles need internet access; the application itself works offline apart from tiles. |
| Compose stack starts but schema is missing | The PostGIS image applies `database/schema/schema.sql` only on a fresh volume. Run `docker compose … down -v` and `up --build` again. |
| Duplicate suggestions feel too strict or loose | Thresholds and weights live in `ai/duplicate_detection/detector.py` (`REVIEW_THRESHOLD`, `STRONG_THRESHOLD`, component weights). |
| Port 3000 busy | Start the frontend with `npm run dev -- -p 3001` and add the new origin to backend `CORS_ORIGINS`. |
