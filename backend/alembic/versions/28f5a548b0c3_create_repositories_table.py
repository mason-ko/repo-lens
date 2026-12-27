"""create repositories table

Revision ID: 28f5a548b0c3
Revises: fdd62b51799c
Create Date: 2026-12-27 17:09:16.756041

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "28f5a548b0c3"
down_revision: str | Sequence[str] | None = "fdd62b51799c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema.

    First real migration after the empty Phase 0-5 baseline: creates the
    ``repositories`` table (docs/DATA_MODEL.md section 2) with the unique
    ``(provider, external_id)`` constraint that makes re-sync idempotent
    (DEVELOPMENT_PLAN Phase 1 criterion "재동기화 시 중복 레코드 생성 안 됨").

    Column definitions mirror ``app.domain.repositories.models.Repository``
    one-for-one (type, nullability, constraint name); verified with
    ``alembic upgrade head`` + ``alembic check`` (Phase 1-1 report).
    """
    op.create_table(
        "repositories",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("external_id", sa.String(length=64), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("visibility", sa.String(length=16), nullable=False),
        sa.Column("html_url", sa.String(length=512), nullable=False),
        sa.Column("clone_url", sa.String(length=512), nullable=False),
        sa.Column("default_branch", sa.String(length=255), nullable=True),
        sa.Column("created_at_remote", sa.DateTime(), nullable=True),
        sa.Column("updated_at_remote", sa.DateTime(), nullable=True),
        sa.Column("last_commit_at_remote", sa.DateTime(), nullable=True),
        sa.Column("local_path", sa.String(length=1024), nullable=True),
        sa.Column("last_synced_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "provider", "external_id", name="uq_repositories_provider_external_id"
        ),
    )


def downgrade() -> None:
    """Downgrade schema.

    Drops the ``repositories`` table. Domain data (Phase 1 onward) is removed
    with it; the Phase 0-5 baseline itself created no objects.
    """
    op.drop_table("repositories")
