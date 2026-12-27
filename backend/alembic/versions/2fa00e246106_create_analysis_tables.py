"""create analysis tables

Revision ID: 2fa00e246106
Revises: 28f5a548b0c3
Create Date: 2026-12-27

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "2fa00e246106"
down_revision: str | Sequence[str] | None = "28f5a548b0c3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema.

    Creates the Phase 3 analysis tables (docs/DATA_MODEL.md section 2):
    ``analysis_runs`` (one analysis execution per repository) and
    ``repository_facts`` (structured facts collected by the static
    analyzers), with the recommended unique
    ``(analysis_run_id, category, fact_key)`` constraint that makes fact
    upserts idempotent (P3-1 spec; naming mirrors
    ``uq_repositories_provider_external_id``).

    Column definitions mirror ``app.domain.analysis.models`` one-for-one
    (type, nullability, constraint name). Deliberate deviation from the
    DATA_MODEL field list, per the Coordinator ruling on the P3-1
    commit_sha question (2026-12-27, to be recorded as PROJECT_CONTEXT
    7.4 decision 11): ``commit_sha`` is nullable — the PENDING-at-creation
    lifecycle (7.4 decision 6) precedes git-history collection (decision
    5), and decision 9's no-local-clone FAILED path can never produce a
    HEAD sha. Enum-like columns carry no CHECK constraints (7.4 decision
    6 — generous schema); allowed values are app-layer constants in
    ``app.domain.analysis.models``.
    """
    op.create_table(
        "analysis_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("repository_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("commit_sha", sa.String(length=40), nullable=True),
        sa.Column("analyzer_version", sa.String(length=32), nullable=False),
        sa.Column("prompt_version", sa.String(length=64), nullable=True),
        sa.Column("evaluation_schema_version", sa.String(length=32), nullable=False),
        sa.Column("model_identifier", sa.String(length=255), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["repository_id"], ["repositories.id"]),
    )
    op.create_table(
        "repository_facts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("analysis_run_id", sa.Uuid(), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("fact_key", sa.String(length=128), nullable=False),
        sa.Column("value_json", sa.Text(), nullable=False),
        sa.Column("availability", sa.String(length=16), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("collected_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["analysis_run_id"], ["analysis_runs.id"]),
        sa.UniqueConstraint(
            "analysis_run_id",
            "category",
            "fact_key",
            name="uq_repository_facts_run_category_key",
        ),
    )


def downgrade() -> None:
    """Downgrade schema.

    Drops both analysis tables (facts first — ``repository_facts`` carries
    the foreign key into ``analysis_runs``). Analysis history created by
    Phase 3 onward is removed with them.
    """
    op.drop_table("repository_facts")
    op.drop_table("analysis_runs")
