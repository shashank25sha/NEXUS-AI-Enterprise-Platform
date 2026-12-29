"""document intelligence"""
from alembic import op
import sqlalchemy as sa
revision = "0003_document_intelligence"
down_revision = "0002_tenant_controls"
branch_labels = None
depends_on = None
def upgrade():
    op.create_table("documents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("organization_id", sa.String(36), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("uploaded_by", sa.String(36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("filename", sa.String(255), nullable=False), sa.Column("stored_name", sa.String(255), nullable=False, unique=True),
        sa.Column("extension", sa.String(16), nullable=False), sa.Column("content_type", sa.String(150), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False), sa.Column("status", sa.String(24), nullable=False, server_default="processing"),
        sa.Column("extracted_text", sa.Text(), nullable=False, server_default=""), sa.Column("page_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("collection", sa.String(120), nullable=True), sa.Column("tags", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("metadata_json", sa.JSON(), nullable=False, server_default="{}"), sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_documents_organization_id", "documents", ["organization_id"])
    op.create_index("ix_documents_status", "documents", ["status"])
    op.create_index("ix_documents_collection", "documents", ["collection"])
def downgrade():
    op.drop_index("ix_documents_collection", table_name="documents")
    op.drop_index("ix_documents_status", table_name="documents")
    op.drop_index("ix_documents_organization_id", table_name="documents")
    op.drop_table("documents")
