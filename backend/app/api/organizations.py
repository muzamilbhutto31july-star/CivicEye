import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user, org_ids_for, require_roles
from app.core.security import hash_password
from app.models import Department, Organization, OrganizationSubscription, Role, Subscription, User, UserRole
from app.schemas.orgs import DepartmentCreateIn, DepartmentOut, OrgRegisterIn, OrganizationOut, StaffInviteIn
from app.services import audit as audit_service

router = APIRouter(prefix="/api/organizations", tags=["organizations"])


@router.post("/register", response_model=OrganizationOut, status_code=status.HTTP_201_CREATED)
def register_organization(payload: OrgRegisterIn, db: Annotated[Session, Depends(get_db)]):
    if db.scalar(select(User).where(User.email == payload.admin_email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.")
    if db.scalar(select(Organization).where(Organization.name == payload.organization_name)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An organization with this name already exists.")

    org = Organization(
        name=payload.organization_name,
        organization_type=payload.organization_type,
        city=payload.city,
        address=payload.address,
        email=payload.organization_email,
        status="PENDING",
    )
    db.add(org)
    db.flush()

    admin = User(
        full_name=payload.admin_full_name,
        email=payload.admin_email,
        password_hash=hash_password(payload.admin_password),
        city=payload.city,
    )
    db.add(admin)
    db.flush()

    roles = {r.role_name: r for r in db.scalars(select(Role))}
    db.add(UserRole(user_id=admin.user_id, role_id=roles["ORG_ADMIN"].role_id,
                    organization_id=org.organization_id))
    audit_service.record(db, user_id=admin.user_id, action="ORGANIZATION_REGISTERED",
                         entity_type="organization", entity_id=org.organization_id,
                         details={"name": org.name})
    db.commit()
    db.refresh(org)
    return org


@router.get("", response_model=list[OrganizationOut])
def list_organizations(user: Annotated[User, Depends(require_roles("SUPER_ADMIN"))],
                       db: Annotated[Session, Depends(get_db)]):
    return db.scalars(select(Organization).order_by(Organization.created_at.desc())).all()


@router.patch("/{organization_id}/status")
def set_organization_status(organization_id: uuid.UUID, status_value: str,
                            user: Annotated[User, Depends(require_roles("SUPER_ADMIN"))],
                            db: Annotated[Session, Depends(get_db)]):
    if status_value not in ("PENDING", "ACTIVE", "SUSPENDED"):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Invalid status value.")
    org = db.get(Organization, organization_id)
    if org is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Organization not found.")
    org.status = status_value
    audit_service.record(db, user_id=user.user_id, action="ORGANIZATION_STATUS_CHANGED",
                         entity_type="organization", entity_id=org.organization_id,
                         details={"status": status_value})
    db.commit()
    return {"organization_id": str(org.organization_id), "status": org.status}


@router.get("/mine/departments", response_model=list[DepartmentOut])
def my_departments(user: Annotated[User, Depends(require_roles("ORG_ADMIN", "STAFF", "SUPER_ADMIN"))],
                   db: Annotated[Session, Depends(get_db)]):
    orgs = list(org_ids_for(user))
    query = select(Department)
    if orgs:
        query = query.where(Department.organization_id.in_(orgs))
    return db.scalars(query.order_by(Department.name)).all()


@router.post("/mine/departments", response_model=DepartmentOut, status_code=status.HTTP_201_CREATED)
def create_department(payload: DepartmentCreateIn,
                      user: Annotated[User, Depends(require_roles("ORG_ADMIN", "SUPER_ADMIN"))],
                      db: Annotated[Session, Depends(get_db)]):
    orgs = list(org_ids_for(user))
    if not orgs:
        raise HTTPException(status.HTTP_409_CONFLICT, "No active organization is linked to your account.")
    department = Department(organization_id=orgs[0], name=payload.name, description=payload.description)
    db.add(department)
    audit_service.record(db, user_id=user.user_id, action="DEPARTMENT_CREATED",
                         entity_type="department", entity_id=department.department_id,
                         details={"name": payload.name})
    db.commit()
    db.refresh(department)
    return department


def _primary_org(db: Session, user: User):
    from app.core.deps import org_ids_for
    orgs = list(org_ids_for(user))
    if not orgs:
        raise HTTPException(status.HTTP_409_CONFLICT, "No organization is linked to your account.")
    return orgs[0]


@router.get("/mine/subscription")
def my_subscription(user: Annotated[User, Depends(require_roles("ORG_ADMIN", "STAFF", "SUPER_ADMIN"))],
                    db: Annotated[Session, Depends(get_db)]):
    org_id = _primary_org(db, user)
    row = db.execute(
        select(OrganizationSubscription, Subscription)
        .join(Subscription, Subscription.subscription_id == OrganizationSubscription.subscription_id)
        .where(OrganizationSubscription.organization_id == org_id)
        .order_by(OrganizationSubscription.start_date.desc())
        .limit(1)
    ).first()
    if row is None:
        return {"plan_name": None, "subscription_status": None,
                "max_users": None, "current_users": 0}
    org_sub, plan = row
    current = db.scalar(
        select(func.count()).select_from(UserRole)
        .where(UserRole.organization_id == org_id)
    ) or 0
    return {
        "plan_name": plan.plan_name,
        "billing_period": plan.billing_period,
        "subscription_status": org_sub.subscription_status,
        "max_users": plan.max_users,
        "current_users": current,
    }


@router.get("/mine/staff")
def my_staff(user: Annotated[User, Depends(require_roles("ORG_ADMIN", "SUPER_ADMIN"))],
             db: Annotated[Session, Depends(get_db)]):
    org_id = _primary_org(db, user)
    staff_role = db.scalar(select(Role).where(Role.role_name == "STAFF"))
    rows = db.execute(
        select(User)
        .join(UserRole, UserRole.user_id == User.user_id)
        .where(UserRole.organization_id == org_id)
    ).all()
    out = []
    for account in rows:
        role_names = [ur.role.role_name for ur in account.roles if ur.organization_id == org_id]
        out.append({
            "user_id": str(account.user_id),
            "full_name": account.full_name,
            "email": account.email,
            "role": "ORG_ADMIN" if "ORG_ADMIN" in role_names else "STAFF",
            "is_active": bool(account.is_active),
        })
    return out


@router.post("/mine/staff", status_code=status.HTTP_201_CREATED)
def add_staff(payload: StaffInviteIn,
              user: Annotated[User, Depends(require_roles("ORG_ADMIN", "SUPER_ADMIN"))],
              db: Annotated[Session, Depends(get_db)]):
    org_id = _primary_org(db, user)
    if db.scalar(select(User).where(User.email == payload.email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.")

    row = db.execute(
        select(OrganizationSubscription, Subscription)
        .join(Subscription, Subscription.subscription_id == OrganizationSubscription.subscription_id)
        .where(OrganizationSubscription.organization_id == org_id)
        .order_by(OrganizationSubscription.start_date.desc())
        .limit(1)
    ).first()
    if row is not None:
        org_sub, plan = row
        current = db.scalar(
            select(func.count()).select_from(UserRole)
            .where(UserRole.organization_id == org_id)
        ) or 0
        if plan.max_users is not None and current >= plan.max_users:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                f"Plan '{plan.plan_name}' allows {plan.max_users} organization users; "
                f"upgrade the subscription to add more staff.",
            )

    staff_role = db.scalar(select(Role).where(Role.role_name == "STAFF"))
    account = User(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        city=None,
    )
    db.add(account)
    db.flush()
    db.add(UserRole(user_id=account.user_id, role_id=staff_role.role_id, organization_id=org_id))
    audit_service.record(db, user_id=user.user_id, action="STAFF_ACCOUNT_CREATED",
                         entity_type="user", entity_id=account.user_id,
                         details={"organization_id": str(org_id), "email": payload.email})
    db.commit()
    return {"detail": "Staff account created.", "user_id": str(account.user_id)}
