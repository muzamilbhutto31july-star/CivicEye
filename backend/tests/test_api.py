import os
import pathlib
import sys

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(BACKEND_DIR.parent))

os.environ.setdefault("CIVICEYE_SEED_DEMO", "1")

DB_PATH = pathlib.Path("/tmp/civiceye-test.db")
if DB_PATH.exists():
    DB_PATH.unlink()
os.environ["database_url"] = f"sqlite:///{DB_PATH}"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def login(email: str, password: str) -> str:
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_register_login_me():
    payload = {
        "full_name": "Test Citizen",
        "email": "new.citizen@test.dev",
        "password": "Str0ngPass!",
        "city": "Shikarpur",
        "account_type": "CITIZEN",
    }
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201, response.text
    assert response.json()["roles"][0]["role_name"] == "CITIZEN"

    duplicate = client.post("/api/auth/register", json=payload)
    assert duplicate.status_code == 409

    token = login("new.citizen@test.dev", "Str0ngPass!")
    me = client.get("/api/auth/me", headers=auth_header(token))
    assert me.status_code == 200
    assert me.json()["email"] == "new.citizen@test.dev"

    bad = client.post("/api/auth/login", json={"email": "new.citizen@test.dev", "password": "wrong"})
    assert bad.status_code == 401


def test_categories_reference_data():
    response = client.get("/api/categories")
    assert response.status_code == 200
    names = {c["category_name"] for c in response.json()}
    # SRS FR-09 category list
    assert {"Road Damage", "Garbage Accumulation", "Open Manholes"} <= names


def test_complaint_lifecycle_with_ai():
    token = login("citizen@civiceyedemo.com", "Citizen@123")
    headers = auth_header(token)

    create = client.post("/api/complaints", headers=headers, json={
        "title": "Blocked drainage near main market",
        "description": "The drain is fully blocked and sewage water is entering shops near the main market entrance.",
        "category_name": "Drainage and Sewage",
        "location": {"latitude": 27.955, "longitude": 68.638, "address": "Main Bazaar, Shikarpur"},
    })
    assert create.status_code == 201, create.text
    body = create.json()
    reference = body["reference_number"]
    assert reference.startswith("CE-")
    assert body["status"] == "SUBMITTED"
    assert body["ai"]["classification"]["predicted_category"] == "Drainage and Sewage"
    assert body["history"][0]["new_status"] == "SUBMITTED"

    # duplicate report of the same problem from the same citizen
    second = client.post("/api/complaints", headers=headers, json={
        "title": "Drain blocked at main market",
        "description": "Sewage is overflowing from the blocked drain near the main market entrance.",
        "category_name": "Drainage and Sewage",
        "location": {"latitude": 27.9551, "longitude": 68.6381, "address": "Main Bazaar"},
    })
    assert second.status_code == 201
    second_ref = second.json()["reference_number"]

    detail = client.get(f"/api/complaints/{reference}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["duplicates"], "live duplicate detection should flag the second report"
    assert detail.json()["ai"]["classification"]["predicted_category"] == "Drainage and Sewage"

    # citizens cannot perform staff transitions
    forbidden = client.patch(f"/api/complaints/{reference}/status", headers=headers,
                             json={"status": "VERIFIED"})
    assert forbidden.status_code == 409

    # organization admin drives the workflow
    org_token = login("orgadmin@civiceyedemo.com", "Org@123")
    org_headers = auth_header(org_token)

    review = client.patch(f"/api/complaints/{reference}/status", headers=org_headers,
                          json={"status": "UNDER_REVIEW", "remarks": "Checking the report."})
    assert review.status_code == 200, review.text

    verified = client.patch(f"/api/complaints/{reference}/status", headers=org_headers,
                            json={"status": "VERIFIED"})
    assert verified.status_code == 200

    departments = client.get(f"/api/complaints/{reference}/departments", headers=org_headers)
    assert departments.status_code == 200
    department_id = departments.json()[0]["department_id"]

    assigned = client.post(f"/api/complaints/{reference}/assign", headers=org_headers,
                           json={"department_id": department_id})
    assert assigned.status_code == 200, assigned.text
    assert assigned.json()["status"] == "ASSIGNED"

    staff_token = login("staff@civiceyedemo.com", "Staff@123")
    staff_headers = auth_header(staff_token)

    progress = client.patch(f"/api/complaints/{reference}/status", headers=staff_headers,
                            json={"status": "IN_PROGRESS", "remarks": "Team dispatched."})
    assert progress.status_code == 200

    resolved = client.patch(f"/api/complaints/{reference}/status", headers=staff_headers,
                            json={"status": "RESOLVED", "remarks": "Drain cleared, photo uploaded."})
    assert resolved.status_code == 200

    feedback = client.post(f"/api/complaints/{reference}/feedback", headers=headers,
                           json={"rating": 5, "comments": "Fixed quickly, thank you."})
    assert feedback.status_code == 201

    reopened = client.post(f"/api/complaints/{reference}/reopen", headers=headers)
    assert reopened.status_code == 200
    assert reopened.json()["status"] == "REOPENED"

    # incident grouping keeps both complaints as separate records
    incident = client.post(f"/api/complaints/{reference}/incident", headers=org_headers,
                           json={"incident_title": "Main market drainage blockage"})
    assert incident.status_code == 200
    grouped = client.post(f"/api/complaints/{second_ref}/incident", headers=org_headers,
                         json={"incident_id": incident.json()["incident_id"]})
    assert grouped.status_code == 200
    assert incident.json()["incident_id"] == grouped.json()["incident_id"]

    # unauthorized role cannot approve organizations or read audit logs
    citizen_headers = headers
    assert client.get("/api/admin/audit-logs", headers=citizen_headers).status_code == 403
    assert client.get("/api/organizations", headers=citizen_headers).status_code == 403

    # public map never exposes citizen information
    public_map = client.get("/api/complaints/public/map")
    assert public_map.status_code == 200
    assert public_map.json(), "map should include seeded complaints"
    flat = str(public_map.json())
    assert "citizen@civiceyedemo.com" not in flat and "Demo Citizen" not in flat


def test_analytics_and_notifications():
    token = login("citizen@civiceyedemo.com", "Citizen@123")
    headers = auth_header(token)

    summary = client.get("/api/analytics/summary", headers=headers)
    assert summary.status_code == 200
    assert summary.json()["scope"] == "citizen"
    assert summary.json()["total"] >= 2

    notifications = client.get("/api/notifications", headers=headers)
    assert notifications.status_code == 200
    assert any("submitted successfully" in n["message"] for n in notifications.json())

    org_token = login("orgadmin@civiceyedemo.com", "Org@123")
    org_summary = client.get("/api/analytics/summary", headers=auth_header(org_token))
    assert org_summary.status_code == 200
    assert org_summary.json()["scope"] == "organization"


def test_admin_endpoints():
    token = login("admin@civiceyedemo.com", "Admin@123")
    headers = auth_header(token)

    stats = client.get("/api/admin/platform-stats", headers=headers)
    assert stats.status_code == 200
    assert stats.json()["users"] >= 4

    orgs = client.get("/api/organizations", headers=headers)
    assert orgs.status_code == 200
    assert any(o["status"] == "ACTIVE" for o in orgs.json())

    new_category = client.post("/api/admin/categories", headers=headers,
                               json={"category_name": "Noise Pollution"})
    assert new_category.status_code == 201

    logs = client.get("/api/admin/audit-logs", headers=headers)
    assert logs.status_code == 200
    actions = {entry["action"] for entry in logs.json()}
    assert "USER_REGISTERED" in actions or "COMPLAINT_SUBMITTED" in actions


def test_verification_and_password_reset():
    payload = {
        "full_name": "Verify User",
        "email": "verify.user@civiceyedemo.com",
        "password": "Str0ngPass!",
        "city": "Shikarpur",
    }
    assert client.post("/api/auth/register", json=payload).status_code == 201

    requested = client.post("/api/auth/verify/request", json={"email": payload["email"]})
    assert requested.status_code == 200
    token = requested.json()["dev_token"]
    assert client.post("/api/auth/verify", json={"token": token}).status_code == 200

    me_token = login(payload["email"], "Str0ngPass!")
    me = client.get("/api/auth/me", headers=auth_header(me_token)).json()
    assert me["email_verified"] is True

    forgot = client.post("/api/auth/password/forgot", json={"email": payload["email"]})
    assert forgot.status_code == 200
    reset_token = forgot.json()["dev_token"]
    assert client.post("/api/auth/password/reset", json={
        "token": reset_token, "new_password": "NewStr0ngPass!"
    }).status_code == 200
    assert client.post("/api/auth/login", json={
        "email": payload["email"], "password": "Str0ngPass!"
    }).status_code == 401
    assert login(payload["email"], "NewStr0ngPass!")


def test_edit_withdraw_notes_and_evidence_flow():
    token = login("citizen@civiceyedemo.com", "Citizen@123")
    headers = auth_header(token)

    create = client.post("/api/complaints", headers=headers, json={
        "title": "Broken bench at the public park",
        "description": "The park bench near the gate is broken and unsafe for children.",
        "category_name": "Public Property Damage",
        "location": {"latitude": 27.958, "longitude": 68.639, "address": "Public park"},
    })
    assert create.status_code == 201
    reference = create.json()["reference_number"]

    edited = client.put(f"/api/complaints/{reference}", headers=headers, json={
        "title": "Broken bench and swing at the public park",
        "description": "The park bench and one swing near the gate are broken and unsafe for children.",
    })
    assert edited.status_code == 200
    assert edited.json()["title"].startswith("Broken bench and swing")

    org_headers = auth_header(login("orgadmin@civiceyedemo.com", "Org@123"))
    assert client.post(f"/api/complaints/{reference}/notes", headers=org_headers,
                       json={"body": "Site visit scheduled with the parks team."}).status_code == 201
    notes = client.get(f"/api/complaints/{reference}/notes", headers=org_headers).json()
    assert any("parks team" in n["body"] for n in notes)

    staff_headers = auth_header(login("staff@civiceyedemo.com", "Staff@123"))
    # staff cannot read intake complaints that are not yet assigned to the organization
    assert client.get(f"/api/complaints/{reference}/notes", headers=staff_headers).status_code == 403
    # citizens never see internal notes
    detail = client.get(f"/api/complaints/{reference}", headers=headers).json()
    assert detail["internal_notes"] == []
    # organization viewers do see them
    org_detail = client.get(f"/api/complaints/{reference}", headers=org_headers).json()
    assert any("parks team" in n["body"] for n in org_detail["internal_notes"])

    withdrawn = client.post(f"/api/complaints/{reference}/withdraw", headers=headers,
                             json={"reason": "Reported by mistake."})
    assert withdrawn.status_code == 200
    assert withdrawn.json()["status"] == "WITHDRAWN"
    assert client.get("/api/complaints/public/map").status_code == 200


def test_csv_export_and_staff_management():
    citizen_headers = auth_header(login("citizen@civiceyedemo.com", "Citizen@123"))
    csv_response = client.get("/api/analytics/export.csv", headers=citizen_headers)
    assert csv_response.status_code == 200
    assert csv_response.text.startswith("reference_number,title,category,status,priority,created_at")
    assert "CE-" in csv_response.text

    org_headers = auth_header(login("orgadmin@civiceyedemo.com", "Org@123"))
    subscription = client.get("/api/organizations/mine/subscription", headers=org_headers)
    assert subscription.status_code == 200
    assert subscription.json()["plan_name"] == "Free Pilot"
    assert subscription.json()["max_users"] == 5

    created = client.post("/api/organizations/mine/staff", headers=org_headers, json={
        "full_name": "Sanitation Worker",
        "email": "sanitation.worker@civiceyedemo.com",
        "password": "Staff@123",
    })
    assert created.status_code == 201
    staff_login = client.post("/api/auth/login", json={
        "email": "sanitation.worker@civiceyedemo.com", "password": "Staff@123"})
    assert staff_login.status_code == 200

    # the Free Pilot plan ceiling (5 organization users) blocks further staff
    blocked = None
    for index in range(6):
        blocked = client.post("/api/organizations/mine/staff", headers=org_headers, json={
            "full_name": f"Extra Staff {index}",
            "email": f"extra.staff{index}@civiceyedemo.com",
            "password": "Staff@123",
        })
        if blocked.status_code == 409:
            break
    assert blocked is not None and blocked.status_code == 409
    assert "allows" in blocked.json()["detail"]
