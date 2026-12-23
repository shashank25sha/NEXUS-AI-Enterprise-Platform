"""Tenant-scoped settings, AI provider registry, integrations, notifications and health."""
import os
from datetime import datetime, timezone
from typing import Any
import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.api.deps import require_permission
from app.db.session import get_db
from app.models import AuditLog, Membership, User, Role

router = APIRouter(prefix="/control-plane", tags=["Enterprise control plane"])

PROVIDERS = {
    "openai": {"label": "OpenAI", "env": "OPENAI_API_KEY", "models": ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini"], "mode": "cloud"},
    "anthropic": {"label": "Anthropic Claude", "env": "ANTHROPIC_API_KEY", "models": ["claude-3-5-sonnet-latest", "claude-3-7-sonnet-latest"], "mode": "cloud"},
    "google": {"label": "Google Gemini", "env": "GEMINI_API_KEY", "models": ["gemini-2.0-flash", "gemini-2.5-flash"], "mode": "cloud"},
    "ollama": {"label": "Local Ollama", "env": None, "models": ["llama3.2", "qwen2.5", "mistral"], "mode": "local"},
}
INTEGRATIONS = [
    {"id":"google_drive","name":"Google Drive","category":"Storage","description":"Import and index approved workspace files."},
    {"id":"sharepoint","name":"Microsoft SharePoint","category":"Storage","description":"Connect enterprise document libraries."},
    {"id":"slack","name":"Slack","category":"Communication","description":"Search approved workspace messages and send notifications."},
    {"id":"microsoft_teams","name":"Microsoft Teams","category":"Communication","description":"Deliver workflow and approval notifications."},
    {"id":"postgresql","name":"PostgreSQL","category":"Database","description":"Connect read-only structured data sources."},
    {"id":"salesforce","name":"Salesforce","category":"CRM","description":"Connect customer and sales records."},
    {"id":"webhook","name":"Custom Webhook","category":"Automation","description":"Receive signed events from approved systems."},
]

class SettingsUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=160)
    admin_display_name: str | None = Field(default=None, max_length=80)
    industry: str | None = Field(default=None, max_length=80)
    preferences: dict[str, Any] | None = None
    ai_provider: str | None = None
    ai_model: str | None = None

class IntegrationUpdate(BaseModel):
    enabled: bool
    endpoint: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=1000)

class NotificationRead(BaseModel):
    ids: list[str] = Field(default_factory=list, max_length=200)

@router.get("/overview")
def overview(membership=Depends(require_permission("organization:read")), db: Session = Depends(get_db)):
    org = membership.organization
    settings = org.settings or {}
    rows = db.query(AuditLog).filter(AuditLog.organization_id == org.id).count()
    read_ids = set(settings.get("read_notification_ids", []))
    all_ids = [x[0] for x in db.query(AuditLog.id).filter(AuditLog.organization_id == org.id).all()]
    unread = sum(1 for item in all_ids if item not in read_ids)
    return {"organization": {"id": org.id, "name": org.name, "industry": org.industry, "admin_display_name": settings.get("admin_display_name", "Admin")}, "role": membership.role.name,
            "audit_events": rows, "notifications": unread, "providers_configured": sum(1 for p in PROVIDERS if provider_ready(p)),
            "integrations_enabled": sum(1 for v in settings.get("integrations", {}).values() if v.get("enabled")),
            "api_status": "operational", "database_status": "connected", "generated_at": datetime.now(timezone.utc).isoformat()}

def provider_ready(key: str) -> bool:
    spec = PROVIDERS[key]
    if key == "ollama": return bool(os.getenv("OLLAMA_BASE_URL"))
    return bool(os.getenv(spec["env"] or "", "").strip())

@router.get("/providers")
def providers(membership=Depends(require_permission("organization:read"))):
    selected = (membership.organization.settings or {}).get("ai_provider", os.getenv("AI_DEFAULT_PROVIDER", "openai"))
    model = (membership.organization.settings or {}).get("ai_model", os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    return {"selected_provider": selected, "selected_model": model, "items": [{"id":k,"name":v["label"],"mode":v["mode"],"models":v["models"],"configured":provider_ready(k),"configuration":"environment" if k!="ollama" else "local endpoint"} for k,v in PROVIDERS.items()],
            "security_note":"API secrets are read from server environment variables and are never returned or stored in workspace settings."}

@router.put("/settings")
def update_settings(payload: SettingsUpdate, membership=Depends(require_permission("organization:update")), db: Session = Depends(get_db)):
    org = membership.organization; current = dict(org.settings or {})
    if payload.name is not None: org.name = payload.name.strip()
    if payload.industry is not None: org.industry = payload.industry.strip()
    if payload.admin_display_name is not None:
        display_name = payload.admin_display_name.strip()
        if len(display_name) > 80: raise HTTPException(400, "Admin display name must be 80 characters or fewer")
        current["admin_display_name"] = display_name or "Admin"
    if payload.preferences is not None: current["preferences"] = payload.preferences
    if payload.ai_provider is not None:
        if payload.ai_provider not in PROVIDERS: raise HTTPException(400, "Unsupported AI provider")
        if not provider_ready(payload.ai_provider): raise HTTPException(400, f"{PROVIDERS[payload.ai_provider]['label']} is not configured on the server")
        current["ai_provider"] = payload.ai_provider
    if payload.ai_model is not None: current["ai_model"] = payload.ai_model[:120]
    org.settings = current
    db.add(AuditLog(organization_id=org.id, actor_user_id=membership.user_id, action="workspace.settings_updated", resource_type="settings", resource_id=org.id, details={"fields": [k for k,v in payload.model_dump().items() if v is not None]}))
    db.commit()
    return {"organization":{"id":org.id,"name":org.name,"industry":org.industry,"admin_display_name":org.settings.get("admin_display_name","Admin")},"settings":org.settings}

@router.get("/integrations")
def integrations(membership=Depends(require_permission("organization:read"))):
    configured = (membership.organization.settings or {}).get("integrations", {})
    return {"items":[{**item, "enabled":bool(configured.get(item["id"],{}).get("enabled",False)), "endpoint":configured.get(item["id"],{}).get("endpoint"), "connection":"configured" if configured.get(item["id"],{}).get("enabled") else "not_connected"} for item in INTEGRATIONS],
            "note":"The catalogue and enablement state are persisted. A connector is not considered live until its provider-specific OAuth/API adapter is configured."}

@router.put("/integrations/{integration_id}")
def update_integration(integration_id: str, payload: IntegrationUpdate, membership=Depends(require_permission("organization:update")), db: Session=Depends(get_db)):
    if integration_id not in {x["id"] for x in INTEGRATIONS}: raise HTTPException(404,"Integration not found")
    org=membership.organization; settings=dict(org.settings or {}); integrations=dict(settings.get("integrations",{}))
    integrations[integration_id]={"enabled":payload.enabled,"endpoint":payload.endpoint,"notes":payload.notes,"updated_at":datetime.now(timezone.utc).isoformat()}
    settings["integrations"]=integrations;org.settings=settings
    db.add(AuditLog(organization_id=org.id,actor_user_id=membership.user_id,action="integration.updated",resource_type="integration",resource_id=integration_id,details={"enabled":payload.enabled}))
    db.commit();return {"id":integration_id,"enabled":payload.enabled,"connection":"configured_catalogue_only"}

@router.get("/notifications")
def notifications(limit:int=Query(30,ge=1,le=100),membership=Depends(require_permission("organization:read")),db:Session=Depends(get_db)):
    rows=db.query(AuditLog).filter(AuditLog.organization_id==membership.organization_id).order_by(AuditLog.created_at.desc()).limit(limit).all()
    settings=membership.organization.settings or {}; read=set(settings.get("read_notification_ids",[]))
    return {"items":[{"id":r.id,"title":r.action.replace("."," ").replace("_"," ").title(),"action":r.action,"resource_type":r.resource_type,"details":r.details,"created_at":r.created_at,"read":r.id in read} for r in rows],"total":len(rows)}

@router.post("/notifications/read")
def mark_notifications_read(payload:NotificationRead,membership=Depends(require_permission("organization:read")),db:Session=Depends(get_db)):
    org=membership.organization; settings=dict(org.settings or {}); read=set(settings.get("read_notification_ids",[]))
    allowed={r[0] for r in db.query(AuditLog.id).filter(AuditLog.organization_id==org.id,AuditLog.id.in_(payload.ids)).all()}
    read.update(allowed);settings["read_notification_ids"]=list(read)[-1000:];org.settings=settings;db.commit();return {"marked_read":len(allowed)}


@router.get("/access-security")
def access_security(membership=Depends(require_permission("organization:read")), db: Session=Depends(get_db)):
    """Live, organization-scoped access and security overview."""
    org_id = membership.organization_id
    memberships = db.query(Membership).filter(Membership.organization_id == org_id, Membership.is_active.is_(True)).all()
    records = [{"membership_id": m.id, "user_id": m.user_id, "name": m.user.full_name,
                "email": m.user.email, "role": m.role.name, "active": m.is_active,
                "joined_at": m.created_at.isoformat() if m.created_at else None} for m in memberships]
    roles = db.query(Role).all()
    events = db.query(AuditLog).filter(AuditLog.organization_id == org_id).order_by(AuditLog.created_at.desc()).limit(100).all()
    action_counts = {}
    for event in events:
        action_counts[event.action] = action_counts.get(event.action, 0) + 1
    return {"overview":{"active_members":len(records),"roles_available":len(roles),"recent_security_events":len(events),
                        "current_role":membership.role.name,"organization":membership.organization.name},
            "records":records,"roles":[{"name":r.name,"description":r.description,
                        "permissions":[p.code for p in r.permissions]} for r in roles],
            "insights":{"events_by_action":action_counts,"event_window":"latest 100 organization audit events",
                         "note":"Counts are based on persisted organization-scoped audit logs."}}

@router.get("/health")
def health(membership=Depends(require_permission("organization:read")),db:Session=Depends(get_db)):
    db.execute(__import__('sqlalchemy').text("SELECT 1"))
    return {"status":"operational","api":"healthy","database":"connected","redis_configured":bool(os.getenv("REDIS_URL")),"providers":{k:provider_ready(k) for k in PROVIDERS},"organization_id":membership.organization_id}

@router.post("/research")
async def research(payload:dict, membership=Depends(require_permission("documents:read"))):
    topic=str(payload.get("topic", "")).strip()[:500]
    if len(topic)<3: raise HTTPException(422,"Enter a research topic of at least 3 characters")
    # Research execution is intentionally honest: no fabricated sources or claims of web access.
    provider=(membership.organization.settings or {}).get("ai_provider","openai")
    if not provider_ready(provider): raise HTTPException(503,"Selected AI provider is not configured. Configure its server-side environment key in the deployment before running live research.")
    if not os.getenv("TAVILY_API_KEY"):
        raise HTTPException(503,"A live web-search connector is not configured. Research workspace examples remain demo content; no sources were fabricated.")
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            search=await client.post("https://api.tavily.com/search",json={"api_key":os.getenv("TAVILY_API_KEY"),"query":topic,"search_depth":"advanced","max_results":8})
            search.raise_for_status(); data=search.json()
        return {"topic":topic,"status":"completed","sources":[{"title":x.get("title"),"url":x.get("url"),"content":x.get("content"),"score":x.get("score")} for x in data.get("results",[])],"answer":"Search results retrieved. Review the linked sources and use the AI assistant to synthesize them.","provider":"tavily"}
    except httpx.HTTPError as exc: raise HTTPException(502,"The configured research search provider failed") from exc
