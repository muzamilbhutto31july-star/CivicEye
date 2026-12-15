"""Reference and demo data seeding.

Reference rows (roles, categories, plans) mirror database/seed/seed.sql.
Demo accounts are hashed with bcrypt, so they are created here rather than in SQL.
"""

import uuid

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import (
    Category,
    Department,
    Organization,
    OrganizationSubscription,
    Role,
    Subscription,
    User,
    UserRole,
)

ROLES = [
    ("CITIZEN", "Can submit and track complaints"),
    ("ORG_ADMIN", "Can manage an organization"),
    ("STAFF", "Can handle assigned complaints"),
    ("SUPER_ADMIN", "Can manage the entire platform"),
]

CATEGORIES = [
    ("Road Damage", "Damaged roads and potholes"),
    ("Garbage Accumulation", "Overflowing or uncollected garbage"),
    ("Water Supply", "Water availability, leakage and supply problems"),
    ("Drainage and Sewage", "Blocked drainage and sewage problems"),
    ("Streetlight Failure", "Broken or missing streetlights"),
    ("Open Manholes", "Uncovered or dangerous manholes"),
    ("Public Property Damage", "Damage to public facilities and property"),
    ("Other", "Other public problems"),
]

PLANS = [
    ("Free Pilot", "FREE", 5),
    ("Starter", "MONTHLY", 20),
    ("Professional", "MONTHLY", 100),
    ("Enterprise", "YEARLY", None),
]


def seed_reference_data(db: Session) -> None:
    if db.query(Role).count() == 0:
        for name, desc in ROLES:
            db.add(Role(role_name=name, description=desc))
    if db.query(Category).count() == 0:
        for name, desc in CATEGORIES:
            db.add(Category(category_name=name, description=desc))
    if db.query(Subscription).count() == 0:
        for name, period, max_users in PLANS:
            db.add(Subscription(plan_name=name, billing_period=period, max_users=max_users))
    db.commit()


def seed_demo_data(db: Session) -> None:
    """Idempotent demo dataset for local development and evaluation."""

    if db.query(User).filter(User.email == "admin@civiceyedemo.com").first():
        return

    roles = {r.role_name: r for r in db.query(Role).all()}
    free_plan = db.query(Subscription).filter_by(plan_name="Free Pilot").first()

    super_admin = User(
        full_name="Platform Super Admin",
        email="admin@civiceyedemo.com",
        password_hash=hash_password("Admin@123"),
        city="Shikarpur",
    )
    db.add(super_admin)
    db.flush()
    db.add(UserRole(user_id=super_admin.user_id, role_id=roles["SUPER_ADMIN"].role_id))

    org = Organization(
        name="Shikarpur Municipal Committee",
        organization_type="GOVERNMENT",
        city="Shikarpur",
        address="Municipal Offices, Shikarpur, Sindh",
        email="info@shikarpur-mc.test",
        status="ACTIVE",
    )
    db.add(org)
    db.flush()
    db.add(OrganizationSubscription(organization_id=org.organization_id, subscription_id=free_plan.subscription_id))

    for dep_name, dep_desc in [
        ("Sanitation Department", "Garbage collection and street cleanliness"),
        ("Drainage Department", "Drainage and sewage maintenance"),
        ("Roads Department", "Road repair and maintenance"),
        ("Water Supply Department", "Water supply operations"),
    ]:
        db.add(Department(organization_id=org.organization_id, name=dep_name, description=dep_desc))

    org_admin = User(
        full_name="Municipal Administrator",
        email="orgadmin@civiceyedemo.com",
        password_hash=hash_password("Org@123"),
        city="Shikarpur",
    )
    staff = User(
        full_name="Drainage Staff Officer",
        email="staff@civiceyedemo.com",
        password_hash=hash_password("Staff@123"),
        city="Shikarpur",
    )
    citizen = User(
        full_name="Demo Citizen",
        email="citizen@civiceyedemo.com",
        password_hash=hash_password("Citizen@123"),
        phone="+92-300-0000000",
        city="Shikarpur",
    )
    db.add_all([org_admin, staff, citizen])
    db.flush()

    db.add(UserRole(user_id=org_admin.user_id, role_id=roles["ORG_ADMIN"].role_id, organization_id=org.organization_id))
    db.add(UserRole(user_id=staff.user_id, role_id=roles["STAFF"].role_id, organization_id=org.organization_id))
    db.add(UserRole(user_id=citizen.user_id, role_id=roles["CITIZEN"].role_id))

    db.commit()
