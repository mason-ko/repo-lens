"""create evidence table

Revision ID: ad7dcf45b38f
Revises: 2fa00e246106
Create Date: 2026-12-27

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "ad7dcf45b38f"
down_revision: str | Sequence[str] | None = "2fa00e246106"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema.

    Creates the ``evidence`` table (docs/DATA_MODEL.md section 2 :68-85):
    the verifiable grounding ledger linking every major evaluation claim
    to its sources, with the two foreign keys (``analysis_runs.id``,
    ``repositories.id``) and the lookup index ``(analysis_run_id,
    category)`` that serves the 7.5 decision 10 filters and the
    fact↔evidence category-level join (decision 3). No unique constraint —
    Evidence is append-only within a run (DATA_MODEL does not specify
    one). The consistency rule at :85 (run and repository must refer to
    the same repository) is enforced by the persistence-side guard in
    ``issue_evidence``, not by the schema.

    Column definitions mirror ``app.domain.evidence.models`` one-for-one
    (type, nullability, constraint name). Enum-like columns carry no CHECK
    constraints (P3-1 convention — generous schema); allowed values are
    app-layer constants in ``app.domain.evidence.models``. Verified with
    ``alembic upgrade head`` + ``alembic check`` + a downgrade/upgrade
    round trip (Phase 4-1 report).
    """
    op.create_table(
        "evidence",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("analysis_run_id", sa.Uuid(), nullable=False),
        sa.Column("repository_id", sa.Uuid(), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("source_path", sa.String(length=512), nullable=True),
        sa.Column("locator_json", sa.JSON(), nullable=True),
        sa.Column("observation", sa.Text(), nullable=False),
        sa.Column("excerpt", sa.String(length=2048), nullable=True),
        sa.Column("content_hash", sa.String(length=64), nullable=True),
        sa.Column("collected_at", sa.DateTime(), nullable=False),
        sa.Column("validity_status", sa.String(length=16), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["analysis_run_id"], ["analysis_runs.id"]),
        sa.ForeignKeyConstraint(["repository_id"], ["repositories.id"]),
    )
    op.create_index(
        "ix_evidence_analysis_run_id_category",
        "evidence",
        ["analysis_run_id", "category"],
    )


def downgrade() -> None:
    """Downgrade schema.

    Drops the ``evidence`` table (its lookup index and foreign keys go
    with it). Evidence issued by Phase 4 onward is removed with it; the
    Phase 3 analysis history is untouched.
    """
    op.drop_table("evidence")
