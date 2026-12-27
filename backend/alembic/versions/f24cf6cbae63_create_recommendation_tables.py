"""create recommendation tables

Revision ID: f24cf6cbae63
Revises: 023842aaa24a
Create Date: 2026-12-27

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f24cf6cbae63"
down_revision: str | Sequence[str] | None = "023842aaa24a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema.

    Creates the Phase 6 recommendation tables (docs/DATA_MODEL.md section 2
    :104-137): ``recommendations`` (one comprehensive recommendation per
    analysis run — FK ``analysis_runs.id``; the unique ``analysis_run_id``
    encodes the 0..1 relation at DATA_MODEL :172, naming mirrors
    ``uq_repository_facts_run_category_key``) and ``user_decisions``
    (append-only user decisions — FK ``repositories.id`` plus a nullable
    ``recommendation_id`` FK into ``recommendations`` for decisions made
    directly without one, DATA_MODEL :131; lookup index
    ``ix_user_decisions_repository_id`` for the decision-history listing).
    Tables are created in FK-dependency order (``recommendations`` before
    ``user_decisions``) and dropped in reverse on downgrade — the
    ``analysis_tables`` precedent logic (child first: ``user_decisions``
    carries the foreign key into ``recommendations``).

    Column definitions mirror ``app.domain.recommendation.models`` one-for-one
    (type, nullability, constraint names). Bare foreign keys (no ondelete):
    DATA_MODEL :183 — past AnalysisRun and user decision history are never
    removed unconditionally on deletion/re-analysis. No unique constraint on
    ``user_decisions`` (append-only history — DATA_MODEL :137). Enum-like
    columns carry no CHECK constraints (P3-1 convention — generous schema);
    allowed values are app-layer constants in
    ``app.domain.recommendation.models`` (``RECOMMENDED_CATEGORIES`` —
    DATA_MODEL :118-124; ``RECOMMENDATION_CONFIDENCE_LABELS`` — :113).
    Verified with ``alembic upgrade head`` + ``alembic check`` + a
    downgrade(-1)/upgrade round trip on a temporary SQLite database (P6-1).
    """
    op.create_table(
        "recommendations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("analysis_run_id", sa.Uuid(), nullable=False),
        sa.Column("recommended_category", sa.String(length=32), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("overall_confidence", sa.String(length=16), nullable=False),
        sa.Column("evidence_ids_json", sa.JSON(), nullable=False),
        sa.Column("limitations_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["analysis_run_id"], ["analysis_runs.id"]),
        sa.UniqueConstraint(
            "analysis_run_id",
            name="uq_recommendations_analysis_run_id",
        ),
    )
    op.create_table(
        "user_decisions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("repository_id", sa.Uuid(), nullable=False),
        sa.Column("recommendation_id", sa.Uuid(), nullable=True),
        sa.Column("final_category", sa.String(length=32), nullable=False),
        sa.Column("decision_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["repository_id"], ["repositories.id"]),
        sa.ForeignKeyConstraint(["recommendation_id"], ["recommendations.id"]),
    )
    op.create_index(
        "ix_user_decisions_repository_id",
        "user_decisions",
        ["repository_id"],
    )


def downgrade() -> None:
    """Downgrade schema.

    Drops both recommendation tables, child first — ``user_decisions`` carries
    the foreign key into ``recommendations`` (same ordering logic as the
    ``analysis_tables`` precedent, where ``repository_facts`` is dropped before
    ``analysis_runs``). Recommendations and user decisions persisted by Phase 6
    onward are removed with them; the Phase 3-5 analysis, evidence, and
    evaluation history is untouched.
    """
    op.drop_table("user_decisions")
    op.drop_table("recommendations")
