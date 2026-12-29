from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.api.deps import require_permission
from app.db.session import get_db
from app.models import AgentDefinition, WorkflowDefinition, WorkflowRun, ApprovalRequest, AuditLog

router = APIRouter(prefix="/agents", tags=["Agents, workflows and approvals"])

DEFAULT_AGENTS = [
    ("Research Agent", "research", "Plans research tasks, compares findings and prepares evidence-led briefs.", ["research", "source comparison", "brief writing"]),
    ("Document Agent", "document", "Extracts, classifies and summarizes workspace documents.", ["document analysis", "extraction", "summarization"]),
    ("Data Analyst Agent", "data_analyst", "Profiles structured datasets and explains business metrics.", ["data profiling", "SQL planning", "insight generation"]),
    ("Coding Agent", "coding", "Assists with code review, debugging and implementation planning.", ["code review", "debugging", "technical explanation"]),
    ("Finance Agent", "finance", "Analyzes finance-oriented records and prepares variance summaries.", ["financial analysis", "variance review", "forecast commentary"]),
    ("Communication Agent", "communication", "Drafts business communication for human review.", ["email drafting", "message drafting", "tone review"]),
    ("Personal Assistant", "personal", "Organizes tasks, summaries and follow-up suggestions.", ["task planning", "summaries", "follow-ups"]),
    ("Workflow Coordinator", "workflow", "Coordinates multi-step agent workflows and tracks completion.", ["task routing", "workflow coordination", "status reporting"]),
]

class AgentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    agent_type: str = Field(min_length=2, max_length=60)
    description: str = Field(default="", max_length=2000)
    instructions: str = Field(default="", max_length=6000)
    capabilities: list[str] = Field(default_factory=list, max_length=20)
    enabled: bool = True

class AgentUpdate(BaseModel):
    description: str | None = Field(default=None, max_length=2000)
    instructions: str | None = Field(default=None, max_length=6000)
    enabled: bool | None = None
    capabilities: list[str] | None = Field(default=None, max_length=20)

class WorkflowCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(default="", max_length=3000)
    steps: list[dict] = Field(min_length=1, max_length=20)
    enabled: bool = True

class RunRequest(BaseModel):
    input_data: dict = Field(default_factory=dict)

class ApprovalDecision(BaseModel):
    decision: str = Field(pattern="^(approve|reject)$")
    note: str = Field(default="", max_length=1000)

def _audit(db, membership, action, kind, rid, details=None):
    db.add(AuditLog(organization_id=membership.organization_id, actor_user_id=membership.user_id,
                    action=action, resource_type=kind, resource_id=rid, details=details or {}))

def _seed_agents(db, membership):
    if db.query(AgentDefinition).filter_by(organization_id=membership.organization_id).count():
        return
    for name, kind, desc, caps in DEFAULT_AGENTS:
        db.add(AgentDefinition(organization_id=membership.organization_id, name=name, agent_type=kind,
                               description=desc, instructions="", capabilities=caps, enabled=True))
    db.flush()

def _agent_dict(a):
    return {"id":a.id,"name":a.name,"agent_type":a.agent_type,"description":a.description,
            "instructions":a.instructions,"capabilities":a.capabilities,"enabled":a.enabled,
            "created_at":a.created_at}

def _workflow_dict(w):
    return {"id":w.id,"name":w.name,"description":w.description,"steps":w.steps,
            "enabled":w.enabled,"created_at":w.created_at}

@router.get("")
def list_agents(membership=Depends(require_permission("organization:read")), db: Session=Depends(get_db)):
    _seed_agents(db, membership)
    db.commit()
    rows=db.query(AgentDefinition).filter_by(organization_id=membership.organization_id).order_by(AgentDefinition.created_at).all()
    return {"items":[_agent_dict(a) for a in rows]}

@router.post("", status_code=201)
def create_agent(payload:AgentCreate, membership=Depends(require_permission("agents:manage")), db:Session=Depends(get_db)):
    a=AgentDefinition(organization_id=membership.organization_id, **payload.model_dump())
    db.add(a); db.flush(); _audit(db,membership,"agent.created","agent",a.id,{"name":a.name}); db.commit()
    return _agent_dict(a)

@router.patch("/{agent_id}")
def update_agent(agent_id:str,payload:AgentUpdate,membership=Depends(require_permission("agents:manage")),db:Session=Depends(get_db)):
    a=db.query(AgentDefinition).filter_by(id=agent_id,organization_id=membership.organization_id).one_or_none()
    if not a: raise HTTPException(404,"Agent not found in this workspace")
    for k,v in payload.model_dump(exclude_unset=True).items(): setattr(a,k,v)
    _audit(db,membership,"agent.updated","agent",a.id,{"changed":list(payload.model_dump(exclude_unset=True))}); db.commit()
    return _agent_dict(a)

@router.get("/workflows")
def list_workflows(membership=Depends(require_permission("organization:read")),db:Session=Depends(get_db)):
    rows=db.query(WorkflowDefinition).filter_by(organization_id=membership.organization_id).order_by(WorkflowDefinition.created_at.desc()).all()
    return {"items":[_workflow_dict(w) for w in rows]}

@router.post("/workflows",status_code=201)
def create_workflow(payload:WorkflowCreate,membership=Depends(require_permission("workflows:manage")),db:Session=Depends(get_db)):
    # Steps are declarative agent tasks. No arbitrary code or shell commands are accepted.
    for step in payload.steps:
        if not isinstance(step,dict) or not (step.get("agent_type") or step.get("agent_id")):
            raise HTTPException(422,"Each workflow step must reference an agent_type or agent_id")
        if step.get("action") in {"shell","execute_code","run_sql","delete_data"}:
            raise HTTPException(422,"Direct destructive or arbitrary execution steps are not supported")
    w=WorkflowDefinition(organization_id=membership.organization_id,created_by=membership.user_id,**payload.model_dump())
    db.add(w); db.flush(); _audit(db,membership,"workflow.created","workflow",w.id,{"name":w.name,"steps":len(w.steps)}); db.commit()
    return _workflow_dict(w)

@router.patch("/workflows/{workflow_id}")
def toggle_workflow(workflow_id:str,payload:dict,membership=Depends(require_permission("workflows:manage")),db:Session=Depends(get_db)):
    w=db.query(WorkflowDefinition).filter_by(id=workflow_id,organization_id=membership.organization_id).one_or_none()
    if not w: raise HTTPException(404,"Workflow not found")
    if "enabled" not in payload or not isinstance(payload["enabled"],bool): raise HTTPException(422,"Provide enabled as true or false")
    w.enabled=payload["enabled"]; _audit(db,membership,"workflow.updated","workflow",w.id,{"enabled":w.enabled}); db.commit()
    return _workflow_dict(w)

def _execute_simulated(run, workflow):
    # Agents create controlled orchestration records; they do not perform external actions yet.
    outputs=[]
    for index,step in enumerate(workflow.steps,1):
        outputs.append({"step":index,"agent_type":step.get("agent_type","custom"),
                        "task":step.get("task","Review assigned workspace context"),
                        "status":"completed","mode":"safe_simulation"})
    run.status="completed"
    run.result={"mode":"safe_simulation","message":"Workflow steps were orchestrated and recorded. No external or destructive action was executed.","steps":outputs}
    run.completed_at=datetime.now(timezone.utc)

@router.post("/workflows/{workflow_id}/run",status_code=201)
def run_workflow(workflow_id:str,payload:RunRequest,membership=Depends(require_permission("workflows:manage")),db:Session=Depends(get_db)):
    w=db.query(WorkflowDefinition).filter_by(id=workflow_id,organization_id=membership.organization_id,enabled=True).one_or_none()
    if not w: raise HTTPException(404,"Enabled workflow not found")
    sensitive=any(bool(s.get("requires_approval")) or s.get("action") in {"send_external","publish","payment","external_write"} for s in w.steps)
    run=WorkflowRun(organization_id=membership.organization_id,workflow_id=w.id,started_by=membership.user_id,
                    status="pending_approval" if sensitive else "running",input_data=payload.input_data,result={})
    db.add(run); db.flush()
    approval=None
    if sensitive:
        approval=ApprovalRequest(organization_id=membership.organization_id,workflow_run_id=run.id,requested_by=membership.user_id,
                                 summary=f"Workflow '{w.name}' contains a step marked for human approval.")
        db.add(approval)
    else:
        _execute_simulated(run,w)
    _audit(db,membership,"workflow.run_requested","workflow_run",run.id,{"workflow_id":w.id,"status":run.status})
    db.commit()
    return {"run_id":run.id,"status":run.status,"approval_id":approval.id if approval else None,"result":run.result}

@router.get("/runs")
def list_runs(membership=Depends(require_permission("organization:read")),db:Session=Depends(get_db)):
    rows=db.query(WorkflowRun).filter_by(organization_id=membership.organization_id).order_by(WorkflowRun.created_at.desc()).limit(100).all()
    return {"items":[{"id":r.id,"workflow_id":r.workflow_id,"status":r.status,"input_data":r.input_data,"result":r.result,"created_at":r.created_at,"completed_at":r.completed_at} for r in rows]}

@router.get("/approvals")
def list_approvals(membership=Depends(require_permission("organization:read")),db:Session=Depends(get_db)):
    rows=db.query(ApprovalRequest).filter_by(organization_id=membership.organization_id).order_by(ApprovalRequest.created_at.desc()).limit(100).all()
    return {"items":[{"id":a.id,"workflow_run_id":a.workflow_run_id,"status":a.status,"summary":a.summary,"decision_note":a.decision_note,"created_at":a.created_at,"reviewed_at":a.reviewed_at} for a in rows]}

@router.post("/approvals/{approval_id}/decision")
def decide_approval(approval_id:str,payload:ApprovalDecision,membership=Depends(require_permission("approvals:review")),db:Session=Depends(get_db)):
    a=db.query(ApprovalRequest).filter_by(id=approval_id,organization_id=membership.organization_id).one_or_none()
    if not a: raise HTTPException(404,"Approval request not found")
    if a.status!="pending": raise HTTPException(409,"This approval has already been decided")
    run=db.query(WorkflowRun).filter_by(id=a.workflow_run_id,organization_id=membership.organization_id).one_or_none()
    w=db.query(WorkflowDefinition).filter_by(id=run.workflow_id,organization_id=membership.organization_id).one()
    a.status="approved" if payload.decision=="approve" else "rejected"
    a.reviewed_by=membership.user_id; a.decision_note=payload.note; a.reviewed_at=datetime.now(timezone.utc)
    if payload.decision=="approve": _execute_simulated(run,w)
    else: run.status="rejected"; run.result={"message":"Workflow stopped after approval was rejected.","note":payload.note}; run.completed_at=datetime.now(timezone.utc)
    _audit(db,membership,"approval."+a.status,"approval",a.id,{"workflow_run_id":run.id,"note":payload.note})
    db.commit()
    return {"approval_id":a.id,"status":a.status,"run_status":run.status,"result":run.result}
