"""CivicEye performance / load test (SRS NFR-01 to NFR-05).

Usage (from backend/ directory):
    pip install locust
    locust -f tests/locustfile.py --host http://localhost:8000

Then open http://localhost:8089, set:
    Number of users : 100
    Spawn rate      : 10 users/second
    Host            : http://localhost:8000

SRS targets validated:
    NFR-01  Standard pages < 3 s
    NFR-02  API responses < 2 s (non-AI endpoints)
    NFR-04  100 concurrent users

Headless one-shot (generates report.html + report.csv):
    locust -f tests/locustfile.py --host http://localhost:8000 \\
           --headless -u 100 -r 10 --run-time 60s \\
           --html tests/perf_report.html --csv tests/perf_report
"""

import random

from locust import HttpUser, between, task

CITIZEN_EMAIL    = "citizen@civiceyedemo.com"
CITIZEN_PASSWORD = "Citizen@123"
ORG_EMAIL        = "orgadmin@civiceyedemo.com"
ORG_PASSWORD     = "Org@123"

CATEGORIES = [
    "Road Damage", "Garbage Accumulation",
    "Water Supply", "Drainage and Sewage",
]


class PublicUser(HttpUser):
    """Unauthenticated visitors browsing public endpoints."""
    wait_time = between(1, 3)

    @task(3)
    def public_map(self):
        self.client.get("/api/complaints/public/map")

    @task(1)
    def categories(self):
        self.client.get("/api/categories")

    @task(1)
    def health(self):
        self.client.get("/api/health")


class CitizenUser(HttpUser):
    """Citizen: login → submit complaint → track → analytics."""
    wait_time = between(1, 4)
    token: str = ""
    submitted_refs: list[str] = []

    def on_start(self):
        r = self.client.post("/api/auth/login",
                             json={"email": CITIZEN_EMAIL,
                                   "password": CITIZEN_PASSWORD})
        if r.status_code == 200:
            self.token = r.json().get("access_token", "")

    def _h(self) -> dict:
        return {"Authorization": f"Bearer {self.token}"}

    @task(3)
    def submit_complaint(self):
        lat = 27.955 + random.uniform(-0.01, 0.01)
        lon = 68.638 + random.uniform(-0.01, 0.01)
        r = self.client.post("/api/complaints", headers=self._h(), json={
            "title":       f"Locust test complaint {random.randint(1000, 9999)}",
            "description": "Performance test submitted by Locust to validate SRS NFR-02.",
            "category_name": random.choice(CATEGORIES),
            "location": {"latitude": lat, "longitude": lon,
                         "address": "Locust test location"},
        })
        if r.status_code == 201:
            self.submitted_refs.append(r.json()["reference_number"])

    @task(2)
    def view_complaints(self):
        self.client.get("/api/complaints", headers=self._h())

    @task(2)
    def public_map(self):
        self.client.get("/api/complaints/public/map")

    @task(1)
    def analytics(self):
        self.client.get("/api/analytics/summary", headers=self._h())

    @task(1)
    def notifications(self):
        self.client.get("/api/notifications", headers=self._h())

    @task(1)
    def view_complaint_detail(self):
        if self.submitted_refs:
            ref = random.choice(self.submitted_refs)
            self.client.get(f"/api/complaints/{ref}", headers=self._h())


class OrgAdminUser(HttpUser):
    """Organisation admin: login → view inbox → analytics → hotspots."""
    wait_time = between(2, 5)
    token: str = ""

    def on_start(self):
        r = self.client.post("/api/auth/login",
                             json={"email": ORG_EMAIL, "password": ORG_PASSWORD})
        if r.status_code == 200:
            self.token = r.json().get("access_token", "")

    def _h(self) -> dict:
        return {"Authorization": f"Bearer {self.token}"}

    @task(3)
    def org_complaints(self):
        self.client.get("/api/complaints", headers=self._h())

    @task(2)
    def hotspots(self):
        self.client.get("/api/analytics/hotspots", headers=self._h())

    @task(1)
    def summary(self):
        self.client.get("/api/analytics/summary", headers=self._h())

    @task(1)
    def departments(self):
        self.client.get("/api/organizations/mine/departments", headers=self._h())
