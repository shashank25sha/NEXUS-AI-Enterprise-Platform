"""Enterprise control plane settings.

Workspace preferences and integration enablement use the existing JSON settings
column on organizations; provider secrets remain environment-only. No destructive
schema change is required. This revision marks the control-plane compatibility boundary.
"""
from alembic import op
revision = "0008_enterprise_control_plane"
down_revision = "0007_industry_datasets"
branch_labels = None
depends_on = None

def upgrade():
    pass

def downgrade():
    pass
