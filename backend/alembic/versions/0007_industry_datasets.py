
"""realistic synthetic industry datasets"""
from alembic import op
import sqlalchemy as sa

revision = "0007_industry_datasets"
down_revision = "0006_agents_workflows"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "industry_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("record_type", sa.String(60), nullable=False),
        sa.Column("external_key", sa.String(100), nullable=False),
        sa.Column("display_name", sa.String(200), nullable=False),
        sa.Column("status", sa.String(40), nullable=False, server_default="active"),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("parent_id", sa.String(36), sa.ForeignKey("industry_records.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("organization_id", "record_type", "external_key", name="uq_industry_record_org_type_key"),
    )
    op.create_index("ix_industry_records_organization_id", "industry_records", ["organization_id"])
    op.create_index("ix_industry_record_org_type", "industry_records", ["organization_id", "record_type"])
    op.create_index("ix_industry_record_org_created", "industry_records", ["organization_id", "created_at"])
    op.create_index("ix_industry_records_parent_id", "industry_records", ["parent_id"])
    op.create_table(
        "industry_relationships",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_record_id", sa.String(36), sa.ForeignKey("industry_records.id", ondelete="CASCADE"), nullable=False),
        sa.Column("target_record_id", sa.String(36), sa.ForeignKey("industry_records.id", ondelete="CASCADE"), nullable=False),
        sa.Column("relationship_type", sa.String(80), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("organization_id", "source_record_id", "target_record_id", "relationship_type", name="uq_industry_relationship"),
    )
    op.create_index("ix_industry_relationships_organization_id", "industry_relationships", ["organization_id"])
    op.create_index("ix_industry_relationship_org", "industry_relationships", ["organization_id"])
    op.create_index("ix_industry_relationship_source", "industry_relationships", ["source_record_id"])
    op.create_index("ix_industry_relationship_target", "industry_relationships", ["target_record_id"])
    op.create_table(
        "industry_seed_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("seed_version", sa.String(40), nullable=False),
        sa.Column("record_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("relationship_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("organization_id", "seed_version", name="uq_industry_seed_org_version"),
    )
    op.create_index("ix_industry_seed_runs_organization_id", "industry_seed_runs", ["organization_id"])

def downgrade():
    op.drop_table("industry_seed_runs")
    op.drop_table("industry_relationships")
    op.drop_table("industry_records")
