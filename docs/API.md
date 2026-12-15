# CivicEye API reference (v0.1)

Base URL in development: `http://localhost:8000`.
Interactive OpenAPI docs: `http://localhost:8000/docs`.

Authentication uses JWT bearer tokens (`Authorization: Bearer <token>`) issued by `/api/auth/login`.

## Auth

| Method | Path | Body | Notes |
|---|---|---|---|
| POST | `/api/auth/register` | full_name, email, password, phone?, city? | Creates a CITIZEN account |
| POST | `/api/auth/login` | email, password | Returns token + user profile |
| GET | `/api/auth/me` | – | Current user profile |
| POST | `/api/auth/verify/request` | email | Sends verification instructions (dev token echo) |
| POST | `/api/auth/verify` | token | Marks the account email-verified |
| POST | `/api/auth/password/forgot` | email | Sends reset instructions (dev token echo) |
| POST | `/api/auth/password/reset` | token, new_password | Sets a new password |

## Complaints

| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `/api/complaints` | citizen | Submit report (title, description, category, location) |
| GET | `/api/complaints` | any role | Role-scoped list (own / organization / all) |
| GET | `/api/complaints/public/map` | public | Map points without personal data |
| GET | `/api/complaints/{reference}` | owner, org staff, super admin | Full detail incl. history + AI analysis |
| PATCH | `/api/complaints/{reference}/status` | role-checked | Workflow transition with remarks |
| POST | `/api/complaints/{reference}/assign` | org admin | Assign to department/staff |
| POST | `/api/complaints/{reference}/incident` | org admin | Group complaint under an incident |
| GET | `/api/complaints/{reference}/duplicates` | org staff | Advisory duplicate candidates |
| GET | `/api/complaints/{reference}/departments` | org admin | Departments available for assignment |
| POST | `/api/complaints/{reference}/feedback` | submitting citizen | Rating 1-5 after resolution |
| POST | `/api/complaints/{reference}/reopen` | submitting citizen | Dispute resolution |
| POST | `/api/complaints/{reference}/images` | owner, org staff | Multipart image upload (type/size validated) |
| PUT | `/api/complaints/{reference}` | owner | Edit title/description/category while SUBMITTED |
| POST | `/api/complaints/{reference}/withdraw` | owner | Withdraw before resolution (terminal WITHDRAWN) |
| GET/POST | `/api/complaints/{reference}/notes` | org staff | Internal notes, hidden from citizens |

Status workflow: SUBMITTED → UNDER_REVIEW → VERIFIED → ASSIGNED → IN_PROGRESS → RESOLVED → CLOSED,
with REJECTED, REOPENED and WITHDRAWN branches. Allowed transitions and the roles that may perform
them are defined in `backend/app/services/workflow.py`.

## Organizations

| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `/api/organizations/register` | public | Register organization + first admin (PENDING) |
| GET | `/api/organizations` | super admin | List organizations |
| PATCH | `/api/organizations/{id}/status` | super admin | Approve/suspend |
| GET | `/api/organizations/mine/departments` | org staff | List own departments |
| POST | `/api/organizations/mine/departments` | org admin | Create department |
| GET | `/api/organizations/mine/subscription` | org staff | Current plan, status and user counts |
| GET | `/api/organizations/mine/staff` | org admin | List organization users |
| POST | `/api/organizations/mine/staff` | org admin | Create staff account (respects plan user limits) |

## Analytics, notifications, admin, meta

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/api/analytics/summary` | any role | Role-aware statistics |
| GET | `/api/analytics/hotspots` | any role | Geographic hotspot clusters |
| GET | `/api/analytics/export.csv` | any role | Role-aware CSV download of complaints |
| GET | `/api/notifications` | any role | Own notifications |
| PATCH | `/api/notifications/{id}/read` | owner | Mark read |
| GET | `/api/admin/users` | super admin | Manage users |
| PATCH | `/api/admin/users/{id}/status` | super admin | Suspend/reactivate |
| GET/POST | `/api/admin/categories` | super admin | Manage categories |
| PATCH | `/api/admin/categories/{id}/deactivate` | super admin | Deactivate category |
| GET | `/api/admin/audit-logs` | super admin | Audit trail |
| GET | `/api/admin/platform-stats` | super admin | Platform counters |
| GET | `/api/categories` | public | Active categories |
| GET | `/api/plans` | public | Subscription plans |
| GET | `/api/health` | public | Service health |

## Organization isolation rules

- Staff and org admins only see complaints belonging to their organization.
- In the pilot, org admins additionally see the intake queue: complaints with status
  SUBMITTED, UNDER_REVIEW or VERIFIED that are not yet linked to an organization, because
  verification must happen before assignment can attach the complaint to the organization.
- Super admins see everything; citizens only see their own complaints.
