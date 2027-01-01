from alembic import op
from backend.app.media_schema import M, tables

revision = "0002"
down_revision = "0001"


def upgrade():
    M.create_all(op.get_bind(), tables=tables, checkfirst=False)


def downgrade():
    raise RuntimeError("Destructive downgrade disabled")
