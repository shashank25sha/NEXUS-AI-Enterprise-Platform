import os
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router
from app.api.documents import router as documents_router
from app.api.knowledge import router as knowledge_router
from app.api.structured import router as structured_router
from app.api.assistant import router as assistant_router
from app.api.agents import router as agents_router
from app.api.industry_data import router as industry_data_router
from app.api.control_plane import router as control_plane_router
from app.services.industry_seed import seed_industry_datasets
from app.db.session import SessionLocal
from app.services.demo_seed import seed_demo

app = FastAPI(
    title="NEXUS API",
    description="Multi-industry enterprise knowledge and research platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173").split(",") if x.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")
app.include_router(documents_router, prefix="/api/v1")
app.include_router(knowledge_router, prefix="/api/v1")
app.include_router(structured_router, prefix="/api/v1")
app.include_router(assistant_router, prefix="/api/v1")
app.include_router(agents_router, prefix="/api/v1")
app.include_router(industry_data_router, prefix="/api/v1")
app.include_router(control_plane_router, prefix="/api/v1")

@app.on_event("startup")
def startup_seed_demo():
    if os.getenv("NEXUS_SKIP_STARTUP_SEED") == "1":
        return
    db = SessionLocal()
    try:
        seed_demo(db)
        seed_result = seed_industry_datasets(db)
        logging.getLogger("nexus.startup").info("NEXUS synthetic industry data initialized: %s", seed_result)
    finally:
        db.close()

@app.get("/")
def root():
    return {"name": "NEXUS API", "version": "1.0.0", "status": "running"}

@app.get("/api/health")
def legacy_health():
    return {"status": "healthy", "service": "nexus-api", "version": "1.0.0"}
