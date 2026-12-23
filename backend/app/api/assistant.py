from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.api.deps import require_permission
from app.db.session import get_db
from app.services.native_chat import handle
from app.models import AuditLog

router = APIRouter(prefix="/assistant", tags=["NEXUS Native Conversational Engine"])

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=6000)
    history: list[dict] = Field(default_factory=list, max_length=12)
    display_name: str | None = Field(default=None, max_length=100)

@router.get("/status")
def assistant_status(membership=Depends(require_permission("organization:read"))):
    return {"available": True, "provider": "native", "model": "NEXUS Native Conversation Engine", "workspace_id": membership.organization_id, "mode": "model-free", "features": ["small-talk", "intent matching", "workspace navigation", "authorized data lookup", "document listing", "template responses"]}

@router.post("/chat")
def chat(payload: ChatRequest, membership=Depends(require_permission("documents:read")), db: Session = Depends(get_db)):
    display_name = payload.display_name or ""
    result = handle(payload.message, db, membership.organization_id, display_name, payload.history)
    db.add(AuditLog(organization_id=membership.organization_id, actor_user_id=membership.user_id, action="assistant.native_message", resource_type="assistant", resource_id=membership.organization_id, details={"mode": result.get("mode", "conversation"), "engine": "native", "record_count": result.get("record_count", 0)}))
    db.commit()
    return {**result, "provider": "native", "model": "NEXUS Native Conversation Engine", "sources": [], "grounding": "built-in conversation sets and organization-scoped database tools"}
