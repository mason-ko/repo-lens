"""create evaluations table

Revision ID: 023842aaa24a
Revises: ad7dcf45b38f
Create Date: 2026-12-27

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "023842aaa24a"
down_revision: str | Sequence[str] | None = "ad7dcf45b38f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema.

    Creates the ``evaluations`` table (docs/DATA_MODEL.md section 2
    :87-101): per-criterion AI interpretation results, one row per
    evaluation item, linked to the analysis run that produced them
    (FK ``analysis_runs.id``; DATA_MODEL :171 — AnalysisRun 1 --- N
    Evaluation). The lookup index ``ix_evaluations_analysis_run_id``
    serves the re-evaluation history listing (``list_evaluations``).
    No unique constraint — evaluation rows are append-only within a run
    (DATA_MODEL does not specify one; the Evidence precedent).

    Column definitions mirror ``app.domain.evaluation.models``
    one-for-one (type, nullability, index name). ``score`` NULL means an
    unevaluable (deferred) judgement, never zero (DATA_MODEL :102).
    Deviations recorded per the P5-5 Coordinator rulings:
    ``missing_information_json`` is an additional **nullable** JSON
    column (R3 — not in DATA_MODEL; preserves the validated P5-3 schema
    output for the Phase 6 NEEDS_REVIEW display, no information loss);
    ``grade`` is kept for DATA_MODEL fidelity but is always NULL in the
    MVP (R4 — score/grade generation is out of scope). Enum-like columns
    carry no CHECK constraints (P3-1 convention — generous schema);
    allowed values are app-layer constants in
    ``app.domain.evaluation.models``. Verified with ``alembic upgrade
    head`` + ``alembic check`` + a downgrade/upgrade round trip (P4-1
    evidence migration precedent).
    """
    op.create_table(
        "evaluations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("analysis_run_id", sa.Uuid(), nullable=False),
        sa.Column("criterion", sa.String(length=64), nullable=False),
        sa.Column("score", sa.Integer(), nullable=True),
        sa.Column("grade", sa.String(length=32), nullable=True),
        sa.Column("reasoning", sa.Text(), nullable=False),
        sa.Column("confidence_label", sa.String(length=16), nullable=False),
        sa.Column("evidence_ids_json", sa.JSON(), nullable=False),
        sa.Column("limitations_json", sa.JSON(), nullable=False),
        sa.Column("missing_information_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["analysis_run_id"], ["analysis_runs.id"]),
    )
    op.create_index(
        "ix_evaluations_analysis_run_id",
        "evaluations",
        ["analysis_run_id"],
    )


def downgrade() -> None:
    """Downgrade schema.

    Drops the ``evaluations`` table (its lookup index and foreign key go
    with it). Evaluations persisted by Phase 5 onward are removed with
    it; the Phase 3 analysis history and the Phase 4 evidence ledger are
    untouched.
    """
    op.drop_table("evaluations")
