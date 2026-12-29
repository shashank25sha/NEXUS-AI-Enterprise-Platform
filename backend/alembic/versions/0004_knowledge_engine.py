"""knowledge chunks and pgvector embeddings"""
from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
revision = "0004_knowledge_engine"
down_revision = "0003_document_intelligence"
branch_labels = None
depends_on = None
def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table("knowledge_chunks",
        sa.Column("id",sa.String(36),primary_key=True),
        sa.Column("organization_id",sa.String(36),sa.ForeignKey("organizations.id",ondelete="CASCADE"),nullable=False),
        sa.Column("document_id",sa.String(36),sa.ForeignKey("documents.id",ondelete="CASCADE"),nullable=False),
        sa.Column("chunk_index",sa.Integer(),nullable=False),
        sa.Column("content",sa.Text(),nullable=False),
        sa.Column("token_count",sa.Integer(),nullable=False,server_default="0"),
        sa.Column("embedding",Vector(384),nullable=False),
        sa.Column("source_metadata",sa.JSON(),nullable=False,server_default="{}"),
        sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now()))
    op.create_index("ix_knowledge_chunks_organization_id","knowledge_chunks",["organization_id"])
    op.create_index("ix_knowledge_chunks_document_id","knowledge_chunks",["document_id"])
    op.create_index("ix_knowledge_chunks_org_doc","knowledge_chunks",["organization_id","document_id"])
    op.execute("CREATE INDEX ix_knowledge_chunks_embedding ON knowledge_chunks USING hnsw (embedding vector_cosine_ops)")
def downgrade():
    op.drop_index("ix_knowledge_chunks_embedding",table_name="knowledge_chunks")
    op.drop_index("ix_knowledge_chunks_org_doc",table_name="knowledge_chunks")
    op.drop_index("ix_knowledge_chunks_document_id",table_name="knowledge_chunks")
    op.drop_index("ix_knowledge_chunks_organization_id",table_name="knowledge_chunks")
    op.drop_table("knowledge_chunks")
