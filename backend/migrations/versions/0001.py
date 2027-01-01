from alembic import op

from backend.app.schema import M

revision = "0001"
down_revision = None


def upgrade():
    M.create_all(op.get_bind(), checkfirst=False)


def downgrade():
    raise RuntimeError("Destructive downgrade disabled. Restore a separate backup.")
