"""baseline schema from the existing SQLAlchemy models"""

from alembic import op

from backend.db import Base
from backend import models  # noqa: F401


revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The existing application used create_all. This first revision captures that
    # baseline; subsequent schema changes must be explicit Alembic revisions.
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
