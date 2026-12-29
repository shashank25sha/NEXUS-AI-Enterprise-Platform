import re
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import IntegrityError
from app.db.session import get_db
from app.models import Organization, User, Role, Membership, AuditLog
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, UserResponse, OrganizationResponse, OrganizationUpdateRequest, MemberAddRequest, MemberRoleUpdateRequest
from app.services.security import hash_password, verify_password, create_access_token
from app.services.bootstrap import seed_roles_and_permissions
from app.api.deps import get_current_user, get_current_membership, require_permission

router = APIRouter()

def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:170] or "workspace"

@router.get("/health")
def health():
    return {"status": "healthy", "service": "nexus-api", "version": "1.0.0"}

@router.post("/auth/register", response_model=TokenResponse, status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    seed_roles_and_permissions(db)
    slug_base = slugify(payload.organization_name)
    slug = slug_base
    suffix = 2
    while db.query(Organization).filter_by(slug=slug).first():
        slug = f"{slug_base}-{suffix}"
        suffix += 1
    owner_role = db.query(Role).filter_by(name="Owner").one()
    org = Organization(name=payload.organization_name, slug=slug, industry=payload.industry)
    user = User(full_name=payload.full_name, email=email, password_hash=hash_password(payload.password))
    db.add_all([org, user])
    db.flush()
    membership = Membership(organization_id=org.id, user_id=user.id, role_id=owner_role.id)
    db.add(membership)
    db.add(AuditLog(organization_id=org.id, actor_user_id=user.id, action="organization.created",
                    resource_type="organization", resource_id=org.id, details={"slug": slug}))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Could not create account; check whether the email is already registered")
    return TokenResponse(access_token=create_access_token(user.id), expires_in_minutes=60)

@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter_by(email=payload.email.lower()).one_or_none()
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    memberships = db.query(Membership).filter_by(user_id=user.id, is_active=True).all()
    if memberships:
        for member in memberships:
            db.add(AuditLog(organization_id=member.organization_id, actor_user_id=user.id, action="user.login", resource_type="user", resource_id=user.id, details={"email": user.email}))
    else:
        db.add(AuditLog(actor_user_id=user.id, action="user.login", resource_type="user", resource_id=user.id, details={"email": user.email}))
    db.commit()
    return TokenResponse(access_token=create_access_token(user.id), expires_in_minutes=60)

@router.get("/auth/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return UserResponse(id=user.id, full_name=user.full_name, email=user.email, is_active=user.is_active)

@router.get("/organizations", response_model=list[OrganizationResponse])
def list_organizations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    memberships = db.query(Membership).options(joinedload(Membership.organization), joinedload(Membership.role)).filter_by(user_id=user.id).all()
    return [OrganizationResponse(id=m.organization.id, name=m.organization.name, slug=m.organization.slug,
                                 industry=m.organization.industry, role=m.role.name) for m in memberships]

@router.get("/workspace")
def current_workspace(membership: Membership = Depends(require_permission("organization:read"))):
    org = membership.organization
    if not org.is_active:
        raise HTTPException(status_code=403, detail="This workspace is suspended")
    return {
        "id": org.id, "name": org.name, "slug": org.slug, "industry": org.industry,
        "role": membership.role.name,
        "permissions": sorted(p.code for p in membership.role.permissions),
    }

@router.patch("/workspace")
def update_workspace(payload: OrganizationUpdateRequest,
                     membership: Membership = Depends(require_permission("organization:update")),
                     db: Session = Depends(get_db)):
    org = membership.organization
    org.name = payload.name.strip()
    org.industry = payload.industry
    db.add(AuditLog(organization_id=org.id, actor_user_id=membership.user_id,
                    action="organization.updated", resource_type="organization", resource_id=org.id,
                    details={"name": org.name, "industry": org.industry}))
    db.commit()
    return {"id": org.id, "name": org.name, "slug": org.slug, "industry": org.industry}

@router.get("/workspace/members")
def workspace_members(membership: Membership = Depends(require_permission("members:read")),
                      db: Session = Depends(get_db)):
    rows = db.query(Membership).options(joinedload(Membership.user), joinedload(Membership.role)).filter_by(
        organization_id=membership.organization_id, is_active=True).all()
    return {"items": [{"user_id": row.user.id, "full_name": row.user.full_name,
                       "email": row.user.email, "role": row.role.name,
                       "joined_at": row.created_at} for row in rows]}

@router.post("/workspace/members", status_code=201)
def add_workspace_member(payload: MemberAddRequest,
                         membership: Membership = Depends(require_permission("members:manage")),
                         db: Session = Depends(get_db)):
    target_user = db.query(User).filter_by(email=payload.email.lower(), is_active=True).one_or_none()
    if target_user is None:
        raise HTTPException(status_code=404, detail="User account not found. The person must register before being added.")
    existing = db.query(Membership).filter_by(organization_id=membership.organization_id, user_id=target_user.id).one_or_none()
    if existing and existing.is_active:
        raise HTTPException(status_code=409, detail="This user is already a workspace member")
    role = db.query(Role).filter_by(name=payload.role).one_or_none()
    if role is None:
        raise HTTPException(status_code=400, detail="Unknown role")
    if membership.role.name != "Owner" and payload.role == "Admin":
        raise HTTPException(status_code=403, detail="Only the workspace owner can assign the Admin role")
    if existing:
        existing.is_active = True
        existing.role_id = role.id
        member = existing
    else:
        member = Membership(organization_id=membership.organization_id, user_id=target_user.id, role_id=role.id)
        db.add(member)
    db.add(AuditLog(organization_id=membership.organization_id, actor_user_id=membership.user_id,
                    action="membership.created", resource_type="membership", resource_id=member.id,
                    details={"target_user_id": target_user.id, "role": role.name}))
    db.commit()
    return {"user_id": target_user.id, "full_name": target_user.full_name, "email": target_user.email, "role": role.name}

@router.patch("/workspace/members/{target_user_id}/role")
def update_member_role(target_user_id: str, payload: MemberRoleUpdateRequest,
                       membership: Membership = Depends(require_permission("members:manage")),
                       db: Session = Depends(get_db)):
    target = db.query(Membership).options(joinedload(Membership.role)).filter_by(
        organization_id=membership.organization_id, user_id=target_user_id, is_active=True).one_or_none()
    if target is None:
        raise HTTPException(status_code=404, detail="Workspace member not found")
    if target.role.name == "Owner":
        raise HTTPException(status_code=403, detail="The workspace owner role cannot be changed")
    if membership.role.name != "Owner" and target.role.name == "Admin":
        raise HTTPException(status_code=403, detail="Only the workspace owner can manage an Admin")
    if membership.role.name != "Owner" and payload.role == "Admin":
        raise HTTPException(status_code=403, detail="Only the workspace owner can assign the Admin role")
    role = db.query(Role).filter_by(name=payload.role).one_or_none()
    if role is None:
        raise HTTPException(status_code=400, detail="Unknown role")
    old_role = target.role.name
    target.role_id = role.id
    db.add(AuditLog(organization_id=membership.organization_id, actor_user_id=membership.user_id,
                    action="membership.role_updated", resource_type="membership", resource_id=target.id,
                    details={"target_user_id": target_user_id, "from": old_role, "to": role.name}))
    db.commit()
    return {"user_id": target_user_id, "role": role.name}

@router.delete("/workspace/members/{target_user_id}", status_code=204)
def remove_workspace_member(target_user_id: str,
                            membership: Membership = Depends(require_permission("members:manage")),
                            db: Session = Depends(get_db)):
    target = db.query(Membership).options(joinedload(Membership.role)).filter_by(
        organization_id=membership.organization_id, user_id=target_user_id, is_active=True).one_or_none()
    if target is None:
        raise HTTPException(status_code=404, detail="Workspace member not found")
    if target.role.name == "Owner":
        raise HTTPException(status_code=403, detail="The workspace owner cannot be removed")
    if membership.role.name != "Owner" and target.role.name == "Admin":
        raise HTTPException(status_code=403, detail="Only the workspace owner can remove an Admin")
    target.is_active = False
    db.add(AuditLog(organization_id=membership.organization_id, actor_user_id=membership.user_id,
                    action="membership.deactivated", resource_type="membership", resource_id=target.id,
                    details={"target_user_id": target_user_id}))
    db.commit()
    return None

@router.get("/workspace/security/summary")
def workspace_security_summary(membership: Membership = Depends(require_permission("organization:read")),
                               db: Session = Depends(get_db)):
    member_count = db.query(Membership).filter_by(organization_id=membership.organization_id, is_active=True).count()
    audit_count = db.query(AuditLog).filter_by(organization_id=membership.organization_id).count()
    permissions = sorted(p.code for p in membership.role.permissions)
    return {"organization_id": membership.organization_id, "your_role": membership.role.name,
            "active_members": member_count, "audit_events": audit_count,
            "permission_count": len(permissions), "permissions": permissions,
            "controls": {"membership_scoping": "enabled", "role_based_access": "enabled",
                         "audit_logging": "enabled"}}

@router.get("/workspace/audit")
def workspace_audit(membership: Membership = Depends(require_permission("audit:read")),
                    db: Session = Depends(get_db),
                    limit: int = Query(default=50, ge=1, le=100),
                    offset: int = Query(default=0, ge=0),
                    action: str | None = Query(default=None, max_length=120)):
    query = db.query(AuditLog).filter_by(organization_id=membership.organization_id)
    if action:
        query = query.filter(AuditLog.action == action)
    total = query.count()
    rows = query.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()
    return {"items": [{"id": row.id, "action": row.action, "resource_type": row.resource_type,
                       "resource_id": row.resource_id, "details": row.details,
                       "created_at": row.created_at} for row in rows],
            "pagination": {"total": total, "limit": limit, "offset": offset}}


@router.get("/audit-logs")
def audit_logs(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0), action: str | None = None,
               membership: Membership = Depends(require_permission("audit:read")), db: Session = Depends(get_db)):
    query = db.query(AuditLog).filter(AuditLog.organization_id == membership.organization_id)
    if action: query = query.filter(AuditLog.action.ilike(f"%{action}%"))
    total = query.count()
    rows = query.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()
    return {"total": total, "items": [{"id": r.id, "actor_user_id": r.actor_user_id, "action": r.action, "resource_type": r.resource_type, "resource_id": r.resource_id, "details": r.details, "created_at": r.created_at} for r in rows]}
