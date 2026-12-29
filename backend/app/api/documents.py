from pathlib import Path
from uuid import uuid4
import shutil
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.db.session import get_db, SessionLocal
from app.api.deps import get_current_membership, require_permission
from app.models import Document, AuditLog
from app.services.knowledge import index_document
from app.services.document_extraction import SUPPORTED, MAX_BYTES, extract_document

router = APIRouter(prefix="/documents", tags=["Document intelligence"])
STORAGE = Path("/app/storage")

def process_document(document_id: str):
    db = SessionLocal()
    try:
        doc = db.query(Document).filter_by(id=document_id, is_deleted=False).one_or_none()
        if not doc: return
        path = STORAGE / doc.organization_id / doc.stored_name
        text, pages = extract_document(path, doc.extension)
        doc.extracted_text = text[:10_000_000]
        doc.page_count = pages
        doc.status = "ready"
        doc.error_message = None
        doc.metadata_json = {**(doc.metadata_json or {}), "indexed_chunks": index_document(db, doc)}
        db.commit()
    except Exception as exc:
        db.rollback()
        doc = db.query(Document).filter_by(id=document_id).one_or_none()
        if doc: doc.status = "failed"; doc.error_message = str(exc)[:1000]; db.commit()
    finally: db.close()

def serialize(d):
    return {"id":d.id,"filename":d.filename,"extension":d.extension,"content_type":d.content_type,"size_bytes":d.size_bytes,"status":d.status,"page_count":d.page_count,"collection":d.collection,"tags":d.tags,"metadata":d.metadata_json,"error_message":d.error_message,"created_at":d.created_at,"updated_at":d.updated_at,"text_characters":len(d.extracted_text or "") }

@router.post("", status_code=202)
async def upload_document(background: BackgroundTasks, file: UploadFile = File(...), collection: str | None = None, membership=Depends(require_permission("documents:write")), db: Session = Depends(get_db)):
    filename = Path(file.filename or "upload").name
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED: raise HTTPException(415, f"Unsupported file type. Supported: {', '.join(sorted(SUPPORTED))}")
    org_dir = STORAGE / membership.organization_id; org_dir.mkdir(parents=True, exist_ok=True)
    stored = f"{uuid4().hex}{ext}"; target = org_dir / stored
    size=0
    try:
        with target.open("wb") as out:
            while chunk := await file.read(1024*1024):
                size += len(chunk)
                if size > MAX_BYTES: raise HTTPException(413, "Maximum upload size is 50 MB")
                out.write(chunk)
        if size == 0: raise HTTPException(400, "The uploaded file is empty")
        doc=Document(organization_id=membership.organization_id, uploaded_by=membership.user_id, filename=filename, stored_name=stored, extension=ext, content_type=file.content_type or "application/octet-stream", size_bytes=size, status="queued", collection=collection)
        db.add(doc); db.flush()
        db.add(AuditLog(organization_id=membership.organization_id, actor_user_id=membership.user_id, action="document.uploaded", resource_type="document", resource_id=doc.id, details={"filename":filename,"size_bytes":size}))
        db.commit(); background.add_task(process_document, doc.id)
        return {"document":serialize(doc),"message":"Upload accepted; extraction queued"}
    except Exception:
        target.unlink(missing_ok=True); raise

@router.get("")
def list_documents(q: str | None = None, collection: str | None = None, status: str | None = None, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), membership=Depends(require_permission("documents:read")), db: Session = Depends(get_db)):
    query=db.query(Document).filter_by(organization_id=membership.organization_id, is_deleted=False)
    if q: query=query.filter(Document.filename.ilike(f"%{q}%"))
    if collection: query=query.filter(Document.collection==collection)
    if status: query=query.filter(Document.status==status)
    total=query.count(); items=query.order_by(desc(Document.created_at)).offset(offset).limit(limit).all()
    return {"items":[serialize(x) for x in items],"total":total,"limit":limit,"offset":offset}

@router.get("/collections")
def list_collections(membership=Depends(require_permission("documents:read")), db: Session=Depends(get_db)):
    rows=db.query(Document.collection).filter(Document.organization_id==membership.organization_id, Document.is_deleted.is_(False), Document.collection.is_not(None)).distinct().all()
    return {"items":[r[0] for r in rows]}

@router.get("/{document_id}")
def get_document(document_id: str, membership=Depends(require_permission("documents:read")), db: Session=Depends(get_db)):
    d=db.query(Document).filter_by(id=document_id, organization_id=membership.organization_id, is_deleted=False).one_or_none()
    if not d: raise HTTPException(404,"Document not found")
    return {**serialize(d),"extracted_text":d.extracted_text}

@router.get("/{document_id}/download")
def download_document(document_id: str, membership=Depends(require_permission("documents:read")), db: Session=Depends(get_db)):
    d=db.query(Document).filter_by(id=document_id, organization_id=membership.organization_id, is_deleted=False).one_or_none()
    if not d: raise HTTPException(404,"Document not found")
    path=STORAGE / d.organization_id / d.stored_name
    if not path.exists(): raise HTTPException(404,"Stored file is missing")
    return FileResponse(path, filename=d.filename, media_type=d.content_type)

@router.patch("/{document_id}")
def update_document(document_id: str, payload: dict, membership=Depends(require_permission("documents:write")), db: Session=Depends(get_db)):
    d=db.query(Document).filter_by(id=document_id, organization_id=membership.organization_id, is_deleted=False).one_or_none()
    if not d: raise HTTPException(404,"Document not found")
    if "collection" in payload: d.collection=(str(payload["collection"])[:120] or None) if payload["collection"] is not None else None
    if "tags" in payload:
        if not isinstance(payload["tags"],list) or len(payload["tags"])>30: raise HTTPException(400,"tags must be a list of at most 30 items")
        d.tags=[str(t)[:40] for t in payload["tags"]]
    db.add(AuditLog(organization_id=membership.organization_id, actor_user_id=membership.user_id, action="document.updated", resource_type="document", resource_id=d.id, details={"collection":d.collection,"tags":d.tags}))
    db.commit(); return serialize(d)

@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: str, membership=Depends(require_permission("documents:write")), db: Session=Depends(get_db)):
    d=db.query(Document).filter_by(id=document_id, organization_id=membership.organization_id, is_deleted=False).one_or_none()
    if not d: raise HTTPException(404,"Document not found")
    d.is_deleted=True
    db.add(AuditLog(organization_id=membership.organization_id, actor_user_id=membership.user_id, action="document.deleted", resource_type="document", resource_id=d.id, details={"filename":d.filename}))
    db.commit()
