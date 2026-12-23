from sqlalchemy.orm import Session
from app.models import Role, Permission

ROLE_PERMISSIONS = {
    "Owner": ["organization:read", "organization:update", "members:read", "members:invite", "members:manage", "documents:read", "documents:write", "analytics:read", "analytics:write", "audit:read", "agents:manage", "workflows:manage", "approvals:review"],
    "Admin": ["organization:read", "organization:update", "members:read", "members:invite", "members:manage", "documents:read", "documents:write", "analytics:read", "analytics:write", "audit:read", "agents:manage", "workflows:manage", "approvals:review"],
    "Analyst": ["organization:read", "members:read", "documents:read", "analytics:read"],
    "Member": ["organization:read", "documents:read", "documents:write"],
    "Viewer": ["organization:read", "documents:read"],
}
PERMISSIONS = {
    "organization:read": "View organisation workspace",
    "organization:update": "Update organisation settings",
    "members:read": "View workspace members",
    "members:invite": "Invite workspace members",
    "members:manage": "Manage workspace memberships",
    "documents:read": "Read documents",
    "documents:write": "Upload and manage documents",
    "analytics:read": "View analytics",
    "analytics:write": "Upload and manage structured datasets",
    "audit:read": "View audit events",
    "agents:manage": "Manage workspace AI agents",
    "workflows:manage": "Create and execute workflows",
    "approvals:review": "Review workflow execution approvals",
}

def seed_roles_and_permissions(db: Session):
    permissions = {}
    for code, description in PERMISSIONS.items():
        item = db.query(Permission).filter_by(code=code).one_or_none()
        if item is None:
            item = Permission(code=code, description=description)
            db.add(item)
        permissions[code] = item
    db.flush()
    for role_name, codes in ROLE_PERMISSIONS.items():
        role = db.query(Role).filter_by(name=role_name).one_or_none()
        if role is None:
            role = Role(name=role_name, description=f"{role_name} workspace role")
            db.add(role)
        role.permissions = [permissions[code] for code in codes]
    db.commit()
