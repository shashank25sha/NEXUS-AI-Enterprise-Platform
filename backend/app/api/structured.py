import csv, io, json, statistics
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import StructuredDataset, AuditLog
from app.api.deps import get_current_membership, require_permission

router=APIRouter(prefix="/data", tags=["Structured Data Intelligence"])
MAX_BYTES=15*1024*1024
ALLOWED={"csv","json","xlsx"}

def profile_rows(rows, columns):
    out={"total_rows":len(rows),"total_columns":len(columns),"columns":{}}
    for col in columns:
        vals=[r.get(col) for r in rows]; nonempty=[v for v in vals if v not in (None,"")]
        item={"non_empty":len(nonempty),"missing":len(vals)-len(nonempty),"distinct":len(set(map(str,nonempty)))}
        nums=[]
        for v in nonempty:
            try: nums.append(float(str(v).replace(",","")))
            except (ValueError,TypeError): pass
        if nums:
            item.update({"numeric_count":len(nums),"sum":round(sum(nums),4),"average":round(sum(nums)/len(nums),4),"minimum":min(nums),"maximum":max(nums)})
        out["columns"][col]=item
    return out

@router.post("/datasets",status_code=201)
async def upload_dataset(file: UploadFile=File(...), name: str|None=Form(default=None), membership=Depends(require_permission("analytics:write")), db:Session=Depends(get_db)):
    filename=file.filename or "dataset.csv"; ext=filename.rsplit(".",1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED: raise HTTPException(400,"Supported formats: CSV, JSON and XLSX")
    raw=await file.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES: raise HTTPException(413,"Dataset exceeds 15 MB limit")
    try:
        if ext=="csv":
            text=raw.decode("utf-8-sig"); reader=csv.DictReader(io.StringIO(text)); columns=reader.fieldnames or []; rows=list(reader)
        elif ext=="json":
            obj=json.loads(raw.decode("utf-8-sig")); rows=obj if isinstance(obj,list) else obj.get("rows",[])
            if not rows or not all(isinstance(r,dict) for r in rows): raise ValueError("JSON must contain an array of objects or a rows array")
            columns=list(dict.fromkeys(k for row in rows for k in row.keys()))
        else:
            from openpyxl import load_workbook
            wb=load_workbook(io.BytesIO(raw),read_only=True,data_only=True); ws=wb.active; vals=list(ws.iter_rows(values_only=True)); wb.close()
            if not vals: raise ValueError("Workbook is empty")
            columns=[str(c or f"column_{i+1}") for i,c in enumerate(vals[0])]; rows=[{columns[i]: (str(v) if v is not None else "") for i,v in enumerate(row) if i<len(columns)} for row in vals[1:]]
        if not columns: raise ValueError("No columns were detected")
        if len(rows)>50000: raise ValueError("Maximum 50,000 rows per dataset")
        rows=[{str(k): (v.isoformat() if hasattr(v,"isoformat") else v) for k,v in row.items()} for row in rows]
        prof=profile_rows(rows,columns)
    except Exception as e: raise HTTPException(400,f"Could not read dataset: {e}")
    item=StructuredDataset(organization_id=membership.organization_id,uploaded_by=membership.user_id,name=(name or filename.rsplit(".",1)[0])[:180],filename=filename,file_type=ext,row_count=len(rows),columns=columns,rows=rows,profile=prof)
    db.add(item); db.flush(); db.add(AuditLog(organization_id=membership.organization_id,actor_user_id=membership.user_id,action="dataset.uploaded",resource_type="dataset",resource_id=item.id,details={"filename":filename,"rows":len(rows),"columns":len(columns)})); db.commit()
    return {"id":item.id,"name":item.name,"filename":item.filename,"row_count":item.row_count,"columns":item.columns,"profile":item.profile,"created_at":item.created_at}

@router.get("/datasets")
def list_datasets(membership=Depends(require_permission("analytics:read")),db:Session=Depends(get_db)):
    items=db.query(StructuredDataset).filter_by(organization_id=membership.organization_id,is_deleted=False).order_by(StructuredDataset.created_at.desc()).all()
    return {"items":[{"id":x.id,"name":x.name,"filename":x.filename,"file_type":x.file_type,"row_count":x.row_count,"columns":x.columns,"created_at":x.created_at} for x in items]}

@router.get("/datasets/{dataset_id}")
def get_dataset(dataset_id:str,limit:int=Query(100,ge=1,le=500),offset:int=Query(0,ge=0),membership=Depends(require_permission("analytics:read")),db:Session=Depends(get_db)):
    x=db.query(StructuredDataset).filter_by(id=dataset_id,organization_id=membership.organization_id,is_deleted=False).one_or_none()
    if not x: raise HTTPException(404,"Dataset not found")
    return {"id":x.id,"name":x.name,"filename":x.filename,"row_count":x.row_count,"columns":x.columns,"profile":x.profile,"rows":x.rows[offset:offset+limit]}

@router.get("/datasets/{dataset_id}/query")
def query_dataset(dataset_id:str,q:str=Query(...,min_length=1,max_length=160),limit:int=Query(100,ge=1,le=500),membership=Depends(require_permission("analytics:read")),db:Session=Depends(get_db)):
    x=db.query(StructuredDataset).filter_by(id=dataset_id,organization_id=membership.organization_id,is_deleted=False).one_or_none()
    if not x: raise HTTPException(404,"Dataset not found")
    terms=q.lower().split(); hits=[r for r in x.rows if all(any(t in str(v).lower() for v in r.values()) for t in terms)]
    return {"dataset_id":x.id,"query":q,"matched":len(hits),"items":hits[:limit]}

@router.delete("/datasets/{dataset_id}",status_code=204)
def delete_dataset(dataset_id:str,membership=Depends(require_permission("analytics:write")),db:Session=Depends(get_db)):
    x=db.query(StructuredDataset).filter_by(id=dataset_id,organization_id=membership.organization_id,is_deleted=False).one_or_none()
    if not x: raise HTTPException(404,"Dataset not found")
    x.is_deleted=True; db.add(AuditLog(organization_id=membership.organization_id,actor_user_id=membership.user_id,action="dataset.deleted",resource_type="dataset",resource_id=x.id,details={})); db.commit()
