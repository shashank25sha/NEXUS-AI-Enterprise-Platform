
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, or_, cast, String
from app.db.session import get_db
from app.models import IndustryRecord, IndustryRelationship, IndustrySeedRun, AuditLog
from app.api.deps import require_permission

router = APIRouter(prefix="/industry-data", tags=["Synthetic Industry Datasets"])

@router.get("/summary")
def industry_summary(membership=Depends(require_permission("analytics:read")), db:Session=Depends(get_db)):
    org_id = membership.organization_id
    counts = db.query(IndustryRecord.record_type, func.count(IndustryRecord.id)).filter(
        IndustryRecord.organization_id == org_id).group_by(IndustryRecord.record_type).all()
    seed = db.query(IndustrySeedRun).filter_by(organization_id=org_id).order_by(IndustrySeedRun.created_at.desc()).first()
    total = sum(n for _,n in counts)
    links = db.query(func.count(IndustryRelationship.id)).filter_by(organization_id=org_id).scalar() or 0
    return {"organization_id":org_id,"total_records":total,"total_relationships":links,
            "record_types":[{"type":kind,"count":count} for kind,count in counts],
            "seed_version":seed.seed_version if seed else None,
            "seeded":seed is not None,"synthetic":True}

@router.get("/records")
def list_industry_records(record_type:str|None=None, q:str|None=Query(None,max_length=120),
                          limit:int=Query(50,ge=1,le=200), offset:int=Query(0,ge=0),
                          membership=Depends(require_permission("analytics:read")), db:Session=Depends(get_db)):
    query=db.query(IndustryRecord).filter(IndustryRecord.organization_id==membership.organization_id)
    if record_type: query=query.filter(IndustryRecord.record_type==record_type.lower())
    if q:
        term=f"%{q.strip()}%"
        query=query.filter(or_(IndustryRecord.display_name.ilike(term),IndustryRecord.external_key.ilike(term),
                               IndustryRecord.record_type.ilike(term),cast(IndustryRecord.payload, String).ilike(term)))
    total=query.count()
    rows=query.order_by(IndustryRecord.record_type,IndustryRecord.external_key).offset(offset).limit(limit).all()
    return {"total":total,"limit":limit,"offset":offset,"items":[
        {"id":x.id,"record_type":x.record_type,"external_key":x.external_key,"display_name":x.display_name,
         "status":x.status,"payload":x.payload,"parent_id":x.parent_id,"created_at":x.created_at} for x in rows]}

@router.get("/records/{record_id}")
def get_industry_record(record_id:str,membership=Depends(require_permission("analytics:read")),db:Session=Depends(get_db)):
    x=db.query(IndustryRecord).filter_by(id=record_id,organization_id=membership.organization_id).one_or_none()
    if not x: raise HTTPException(404,"Industry record not found")
    links=db.query(IndustryRelationship).filter(IndustryRelationship.organization_id==membership.organization_id,
        or_(IndustryRelationship.source_record_id==x.id,IndustryRelationship.target_record_id==x.id)).all()
    related_ids={l.target_record_id if l.source_record_id==x.id else l.source_record_id for l in links}
    related=db.query(IndustryRecord).filter(IndustryRecord.organization_id==membership.organization_id,
        IndustryRecord.id.in_(related_ids)).all() if related_ids else []
    lookup={r.id:r for r in related}
    return {"id":x.id,"record_type":x.record_type,"external_key":x.external_key,"display_name":x.display_name,
        "status":x.status,"payload":x.payload,"relationships":[
            {"type":l.relationship_type,"direction":"outgoing" if l.source_record_id==x.id else "incoming",
             "record":{"id":lookup[(l.target_record_id if l.source_record_id==x.id else l.source_record_id)].id,
                       "record_type":lookup[(l.target_record_id if l.source_record_id==x.id else l.source_record_id)].record_type,
                       "display_name":lookup[(l.target_record_id if l.source_record_id==x.id else l.source_record_id)].display_name}}
            for l in links if (l.target_record_id if l.source_record_id==x.id else l.source_record_id) in lookup]}

@router.get("/kpis")
def industry_kpis(membership=Depends(require_permission("analytics:read")),db:Session=Depends(get_db)):
    org_id=membership.organization_id
    rows=db.query(IndustryRecord).filter_by(organization_id=org_id).all()
    by_type={}
    for row in rows: by_type[row.record_type]=by_type.get(row.record_type,0)+1
    amounts=[]
    for row in rows:
        for key,value in row.payload.items():
            if key.endswith("_inr") or key in ("amount","principal","outstanding","available_balance"):
                try: amounts.append(float(value))
                except (TypeError,ValueError): pass
    return {"total_records":len(rows),"record_type_count":len(by_type),
        "records_by_type":by_type,"financial_value_total":round(sum(amounts),2),
        "financial_value_currency":"INR","synthetic":True}
