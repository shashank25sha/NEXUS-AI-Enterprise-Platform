
from datetime import datetime
from uuid import uuid4
from sqlalchemy import String, DateTime, ForeignKey, Integer, Text, JSON, func, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

def new_id(): return str(uuid4())

class IndustryRecord(Base):
    __tablename__ = "industry_records"
    __table_args__ = (
        UniqueConstraint("organization_id", "record_type", "external_key", name="uq_industry_record_org_type_key"),
        Index("ix_industry_record_org_type", "organization_id", "record_type"),
        Index("ix_industry_record_org_created", "organization_id", "created_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    record_type: Mapped[str] = mapped_column(String(60), nullable=False)
    external_key: Mapped[str] = mapped_column(String(100), nullable=False)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="active")
    payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    parent_id: Mapped[str | None] = mapped_column(ForeignKey("industry_records.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

class IndustryRelationship(Base):
    __tablename__ = "industry_relationships"
    __table_args__ = (
        UniqueConstraint("organization_id", "source_record_id", "target_record_id", "relationship_type", name="uq_industry_relationship"),
        Index("ix_industry_relationship_org", "organization_id"),
        Index("ix_industry_relationship_source", "source_record_id"),
        Index("ix_industry_relationship_target", "target_record_id"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    source_record_id: Mapped[str] = mapped_column(ForeignKey("industry_records.id", ondelete="CASCADE"), nullable=False)
    target_record_id: Mapped[str] = mapped_column(ForeignKey("industry_records.id", ondelete="CASCADE"), nullable=False)
    relationship_type: Mapped[str] = mapped_column(String(80), nullable=False)
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

class IndustrySeedRun(Base):
    __tablename__ = "industry_seed_runs"
    __table_args__ = (UniqueConstraint("organization_id", "seed_version", name="uq_industry_seed_org_version"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    seed_version: Mapped[str] = mapped_column(String(40), nullable=False)
    record_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    relationship_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
