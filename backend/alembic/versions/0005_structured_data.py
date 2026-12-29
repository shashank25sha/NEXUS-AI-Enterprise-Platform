"""structured data intelligence"""
from alembic import op
import sqlalchemy as sa
revision = "0005_structured_data"
down_revision = "0004_knowledge_engine"
branch_labels = None
depends_on = None
def upgrade():
    op.create_table("structured_datasets",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("uploaded_by", sa.String(36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("name", sa.String(180), nullable=False), sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("file_type", sa.String(16), nullable=False), sa.Column("row_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("columns", sa.JSON(), nullable=False), sa.Column("rows", sa.JSON(), nullable=False), sa.Column("profile", sa.JSON(), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_structured_datasets_organization_id", "structured_datasets", ["organization_id"])
def downgrade():
    op.drop_index("ix_structured_datasets_organization_id", table_name="structured_datasets")
    op.drop_table("structured_datasets")
