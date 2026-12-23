"""Lightweight deterministic local embeddings; replaceable by a provider adapter."""
import hashlib, math, re
from sqlalchemy.orm import Session
from app.models import Document, KnowledgeChunk
DIM=384

def embed_text(text: str) -> list[float]:
    # Feature-hashed word and character n-grams: offline, deterministic, no external model download.
    vec=[0.0]*DIM
    words=re.findall(r"[a-z0-9_]+", (text or "").lower())
    features=list(words) + [f"{a}_{b}" for a,b in zip(words, words[1:])]
    for word in words:
        padded=f"^{word}$"
        features.extend(padded[i:i+3] for i in range(max(0,len(padded)-2)))
    for feature in features:
        digest=hashlib.blake2b(feature.encode(),digest_size=8).digest()
        n=int.from_bytes(digest[:4],"little") % DIM
        sign=1.0 if digest[4] & 1 else -1.0
        vec[n]+=sign
    norm=math.sqrt(sum(x*x for x in vec)) or 1.0
    return [x/norm for x in vec]

def split_chunks(text: str, size: int=1100, overlap: int=160) -> list[str]:
    clean=re.sub(r"\s+"," ",(text or "")).strip()
    if not clean: return []
    chunks=[]; start=0
    while start < len(clean):
        end=min(len(clean),start+size)
        if end < len(clean):
            boundary=clean.rfind(". ",start+size//2,end)
            if boundary > start: end=boundary+1
        piece=clean[start:end].strip()
        if piece: chunks.append(piece)
        if end >= len(clean): break
        start=max(start+1,end-overlap)
    return chunks

def index_document(db: Session, document: Document) -> int:
    db.query(KnowledgeChunk).filter_by(document_id=document.id, organization_id=document.organization_id).delete(synchronize_session=False)
    pieces=split_chunks(document.extracted_text or "")
    for i,piece in enumerate(pieces):
        db.add(KnowledgeChunk(organization_id=document.organization_id,document_id=document.id,chunk_index=i,content=piece,token_count=len(piece.split()),embedding=embed_text(piece),source_metadata={"filename":document.filename,"collection":document.collection,"page_count":document.page_count}))
    return len(pieces)
