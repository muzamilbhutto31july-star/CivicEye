"""Complaint status workflow rules (SRS FR-29, state machine diagram).

Transitions map target status -> roles allowed to perform them.
Anything not listed is invalid. Verified/assigned complaints are never
editable by citizens (FR-15), and staff cannot manage other organizations'
complaints (organization isolation).
"""

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "SUBMITTED": {"UNDER_REVIEW", "REJECTED", "WITHDRAWN"},
    "UNDER_REVIEW": {"VERIFIED", "REJECTED", "WITHDRAWN"},
    "VERIFIED": {"ASSIGNED", "REJECTED"},
    "ASSIGNED": {"IN_PROGRESS", "ASSIGNED"},
    "IN_PROGRESS": {"RESOLVED"},
    "RESOLVED": {"CLOSED", "REOPENED"},
    "REOPENED": {"ASSIGNED", "IN_PROGRESS"},
    "REJECTED": set(),
    "CLOSED": set(),
    "WITHDRAWN": set(),
}

TRANSITION_ROLES: dict[str, set[str]] = {
    "UNDER_REVIEW": {"ORG_ADMIN", "SUPER_ADMIN"},
    "VERIFIED": {"ORG_ADMIN", "SUPER_ADMIN"},
    "REJECTED": {"ORG_ADMIN", "SUPER_ADMIN"},
    "ASSIGNED": {"ORG_ADMIN", "SUPER_ADMIN"},
    "IN_PROGRESS": {"STAFF", "ORG_ADMIN", "SUPER_ADMIN"},
    "RESOLVED": {"STAFF", "ORG_ADMIN", "SUPER_ADMIN"},
    "CLOSED": {"ORG_ADMIN", "SUPER_ADMIN"},
    "REOPENED": {"CITIZEN", "ORG_ADMIN", "SUPER_ADMIN"},
    "WITHDRAWN": {"CITIZEN", "ORG_ADMIN", "SUPER_ADMIN"},
}

CITIZEN_EDITABLE_STATUSES = {"SUBMITTED"}


class InvalidTransition(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def check_transition(current: str, target: str, role_names: set[str]) -> None:
    allowed_targets = ALLOWED_TRANSITIONS.get(current, set())
    if target not in allowed_targets:
        raise InvalidTransition(
            f"Cannot move complaint from {current} to {target}."
        )
    allowed_roles = TRANSITION_ROLES.get(target, set())
    if not role_names & allowed_roles:
        raise InvalidTransition(
            f"Your role(s) cannot set status {target}."
        )
