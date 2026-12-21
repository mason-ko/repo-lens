"""baseline

Revision ID: fdd62b51799c
Revises: 
Create Date: 2026-12-21 21:50:26.285850

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fdd62b51799c'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema.

    Intentionally empty: Phase 0 establishes the migration foundation only
    (DEVELOPMENT_PLAN Phase 0 completion criterion "DB migration 실행 가능").
    Domain entity schemas (docs/DATA_MODEL.md) arrive in Phase 1 onward; the
    first real migration will follow them. The alembic_version table itself is
    managed by Alembic.
    """


def downgrade() -> None:
    """Downgrade schema.

    Nothing to drop (upgrade created no domain objects); Alembic removes the
    version row when stepping down to base.
    """
