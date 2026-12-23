from alembic import op
import sqlalchemy as sa

revision = "0002_tenant_controls"
down_revision = "0001_core_platform"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("organizations", sa.Column("settings", sa.JSON(), nullable=False, server_default="{}"))
    op.add_column("organizations", sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("memberships", sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()))

def downgrade():
    op.drop_column("memberships", "is_active")
    op.drop_column("organizations", "is_active")
    op.drop_column("organizations", "settings")
