from alembic import op
from backend.app.creator_schema import M, tables

revision = "0003"
down_revision = "0002"


def upgrade():
    M.create_all(op.get_bind(), tables=tables, checkfirst=False)


def downgrade():
    raise RuntimeError("Destructive downgrade disabled")
