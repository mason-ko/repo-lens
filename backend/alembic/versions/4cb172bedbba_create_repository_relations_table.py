"""create repository_relations table

Revision ID: 4cb172bedbba
Revises: f24cf6cbae63
Create Date: 2026-12-28

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "4cb172bedbba"
down_revision: str | Sequence[str] | None = "f24cf6cbae63"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema.

    Creates the Phase 8 comparison table (docs/DATA_MODEL.md section 2
    :139-152): ``repository_relations`` — one comparison result between two
    analysis runs (the N---N relation at :174, PRD FR-08 / Flow C). The
    unique ``uq_repository_relations_pair_type_key`` over
    ``(source_analysis_run_id, target_analysis_run_id, relation_type)`` is
    the DATA_MODEL :152 normalized-pair-key adoption: the schema's
    last-resort defense against same-order pair+type duplicates (reversed
    pairs converge via app-layer normalization in P8-4 — R-81.2 ruling 1;
    naming mirrors ``uq_repository_facts_run_category_key``). The lookup
    index ``ix_repository_relations_source_analysis_run_id`` serves
    run-perspective comparison queries (``ix_evaluations`` precedent;
    minimal single-index choice — R-81.2 ruling 6).

    Column definitions mirror ``app.domain.comparison.models`` one-for-one
    (type, nullability, constraint names): ``similarity_score`` is a
    nullable Integer (NULL = unevaluated/deferred, never zero — DATA_MODEL
    :147/:102), ``explanation`` is NOT NULL Text (the row's existence is
    the fact that a comparison ran — insufficient information is an honest
    service-layer skip, P8-2/P8-4), ``relation_type`` is String(32) with
    the four DATA_MODEL :146 values as app-layer constants (no CHECK —
    generous-schema convention, P3-1). Bare foreign keys (no ondelete):
    DATA_MODEL :183 — past AnalysisRun history is never removed
    unconditionally on deletion/re-analysis.
    Verified with ``alembic upgrade head`` + ``alembic check`` + a
    downgrade(-1)/upgrade round trip on a temporary SQLite database, run
    twice independently (P8-1; P6-1 precedent).
    """
    op.create_table(
        "repository_relations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_analysis_run_id", sa.Uuid(), nullable=False),
        sa.Column("target_analysis_run_id", sa.Uuid(), nullable=False),
        sa.Column("relation_type", sa.String(length=32), nullable=False),
        sa.Column("similarity_score", sa.Integer(), nullable=True),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("evidence_ids_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["source_analysis_run_id"], ["analysis_runs.id"]),
        sa.ForeignKeyConstraint(["target_analysis_run_id"], ["analysis_runs.id"]),
        sa.UniqueConstraint(
            "source_analysis_run_id",
            "target_analysis_run_id",
            "relation_type",
            name="uq_repository_relations_pair_type_key",
        ),
    )
    op.create_index(
        "ix_repository_relations_source_analysis_run_id",
        "repository_relations",
        ["source_analysis_run_id"],
    )


def downgrade() -> None:
    """Downgrade schema.

    Drops ``repository_relations`` (its lookup index goes with the table —
    SQLite drops table indexes on DROP TABLE, the ``user_decisions``
    precedent). Comparison results persisted by Phase 8 onward are removed
    with it; the Phase 3-7 analysis, evidence, evaluation, and recommendation
    history is untouched.
    """
    op.drop_table("repository_relations")
