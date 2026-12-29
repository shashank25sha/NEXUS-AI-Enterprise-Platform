from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.db.session import get_db
from app.api.deps import require_permission
from app.models import Document, KnowledgeChunk, AuditLog
from app.services.knowledge import embed_text, index_document
router=APIRouter(prefix="/knowledge",tags=["Knowledge engine & RAG"])

@router.post("/reindex", status_code=202)
def reindex_documents(membership=Depends(require_permission("documents:write")),db:Session=Depends(get_db)):
    docs=db.query(Document).filter_by(organization_id=membership.organization_id,is_deleted=False,status="ready").all()
    count=0
    for doc in docs: count += index_document(db,doc)
    db.add(AuditLog(organization_id=membership.organization_id,actor_user_id=membership.user_id,action="knowledge.reindexed",resource_type="knowledge",resource_id=membership.organization_id,details={"documents":len(docs),"chunks":count}))
    db.commit()
    return {"documents_indexed":len(docs),"chunks_created":count,"embedding_method":"local_feature_hashing"}

@router.get("/status")
def knowledge_status(membership=Depends(require_permission("documents:read")),db:Session=Depends(get_db)):
    docs=db.query(Document).filter_by(organization_id=membership.organization_id,is_deleted=False,status="ready").count()
    chunks=db.query(KnowledgeChunk).filter_by(organization_id=membership.organization_id).count()
    return {"ready_documents":docs,"indexed_chunks":chunks,"embedding_dimensions":384,"embedding_method":"local_feature_hashing","search_mode":"hybrid_keyword_and_vector"}

@router.get("/search")
def search_knowledge(q:str=Query(...,min_length=2,max_length=500),top_k:int=Query(8,ge=1,le=20),collection:str|None=None,membership=Depends(require_permission("documents:read")),db:Session=Depends(get_db)):
    # Organization filter is applied before ranking to prevent cross-tenant retrieval.
    query=db.query(KnowledgeChunk,Document).join(Document,Document.id==KnowledgeChunk.document_id).filter(KnowledgeChunk.organization_id==membership.organization_id,Document.organization_id==membership.organization_id,Document.is_deleted.is_(False),Document.status=="ready")
    if collection: query=query.filter(Document.collection==collection)
    rows=query.all()
    if not rows: return {"query":q,"items":[],"message":"No indexed content found. Upload documents or run reindex."}
    qterms=set(q.lower().split()); qvec=embed_text(q); ranked=[]
    for chunk,doc in rows:
        terms=set(chunk.content.lower().split()); lexical=len(qterms & terms)/max(1,len(qterms))
        dot=sum(a*b for a,b in zip(qvec,chunk.embedding or [])); vector=max(0.0,min(1.0,(dot+1)/2))
        score=0.55*vector+0.45*lexical
        if score>0.02: ranked.append((score,chunk,doc,lexical,vector))
    ranked.sort(key=lambda x:x[0],reverse=True)
    items=[{"score":round(score,4),"content":chunk.content,"source":{"document_id":doc.id,"filename":doc.filename,"chunk_index":chunk.chunk_index,"collection":doc.collection,"uploaded_at":doc.created_at.isoformat() if doc.created_at else None},"relevance":{"hybrid":round(score,4),"vector":round(vector,4),"keyword":round(lexical,4)}} for score,chunk,doc,lexical,vector in ranked[:top_k]]
    return {"query":q,"items":items,"total":len(items),"search_mode":"hybrid_keyword_and_vector","embedding_method":"local_feature_hashing","note":"Local feature-hashing embeddings provide an offline baseline; model-grade semantic embeddings are planned for AI orchestration."}
