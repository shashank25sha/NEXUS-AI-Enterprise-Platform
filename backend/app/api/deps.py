from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
import jwt
from app.db.session import get_db
from app.models import User, Membership
from app.services.security import decode_access_token

bearer = HTTPBearer(auto_error=False)

def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
                     db: Session = Depends(get_db)) -> User:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    try:
        user_id = decode_access_token(credentials.credentials)
    except (jwt.InvalidTokenError, KeyError):
        raise HTTPException(status_code=401, detail="Invalid or expired access token")
    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).one_or_none()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    return user

def get_current_membership(
    organization_id: str = Header(alias="X-Organization-ID"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Membership:
    membership = db.query(Membership).filter_by(organization_id=organization_id, user_id=user.id, is_active=True).one_or_none()
    if membership is None:
        raise HTTPException(status_code=404, detail="Workspace not found for this user")
    return membership

def require_permission(permission_code: str):
    def checker(membership: Membership = Depends(get_current_membership)):
        codes = {permission.code for permission in membership.role.permissions}
        if permission_code not in codes:
            raise HTTPException(status_code=403, detail="Insufficient workspace permissions")
        return membership
    return checker
