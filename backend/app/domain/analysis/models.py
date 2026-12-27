"""Analysis domain model (docs/DATA_MODEL.md section 2, Phase 3-1).

Field-for-field correspondence with the design document: ``AnalysisRun``
(``id``, ``repository_id``, ``status``, ``commit_sha``, ``analyzer_version``,
``prompt_version``, ``evaluation_schema_version``, ``model_identifier``,
``started_at``, ``completed_at``, ``error_summary``) and ``RepositoryFact``
(``id``, ``analysis_run_id``, ``category``, ``fact_key``, ``value_json``,
``availability``, ``source_type``, ``collected_at``) with the recommended
unique ``(analysis_run_id, category, fact_key)``.

Deliberate deviation recorded for the Coordinator (ruling on the P3-1
commit_sha question, 2026-12-27; to be recorded as PROJECT_CONTEXT section
7.4 decision 11 so the source of truth stays coherent): ``commit_sha`` is
**nullable** although DATA_MODEL does not mark it. The PENDING-at-creation
lifecycle (PROJECT_CONTEXT 7.4 decision 6) precedes git-history collection
(decision 5, the HEAD sha source), and decision 9's no-local-clone FAILED
path can never produce a HEAD sha — a NOT NULL column would make both
shapes unpersistable, and a sentinel value would fabricate a false fact
(availability discipline, decision 3). ``docs/DATA_MODEL.md`` is not
modified (no-contact path).

Conventions carried over from P1-1 (``app.domain.repositories.models``):

- **Timestamps are naive UTC** via the single project-wide clock helper
  ``utc_now_naive`` (imported from the repositories domain rather than
  duplicated — its docstring defines it as *the* single clock helper; the
  cross-domain import of a pure function is the smallest choice, recorded
  in the P3-1 report).
- **String lengths are conventional generous bounds** where the task did
  not pin one (SQLite does not enforce VARCHAR length). Task-pinned
  lengths are kept exactly (``commit_sha`` 40, ``category`` 32,
  ``fact_key`` 128, ``availability`` 16, ``source_type`` 32).
- Enum-like columns carry **no CHECK constraints** (PROJECT_CONTEXT 7.4
  decision 6 — generous schema); the allowed values live here as app-layer
  constants with fast-fail validators (P1-1 upsert convention).
"""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.repositories.models import utc_now_naive
from app.infrastructure.database.base import Base

# PROJECT_CONTEXT 7.4 decision 7 — the nine fact categories.
FACT_CATEGORIES: frozenset[str] = frozenset(
    {
        "structure",
        "languages",
        "manifest",
        "dependencies",
        "documentation",
        "testing",
        "ci",
        "git",
        "size",
    }
)

# ARCHITECTURE section 8 enum subset per PROJECT_CONTEXT 7.4 decision 6.
# CANCELLED is intentionally absent (unused in the MVP); the schema itself
# stays generous — no CHECK constraint — so these are app-layer constants.
RUN_STATUSES: frozenset[str] = frozenset(
    {"PENDING", "RUNNING", "SUCCEEDED", "PARTIALLY_SUCCEEDED", "FAILED"}
)

# Terminal statuses a run may be finished with (finish_analysis_run target).
TERMINAL_RUN_STATUSES: frozenset[str] = frozenset(
    {"SUCCEEDED", "PARTIALLY_SUCCEEDED", "FAILED"}
)

# DATA_MODEL RepositoryFact.availability values.
FACT_AVAILABILITY: frozenset[str] = frozenset(
    {"PRESENT", "ABSENT", "UNKNOWN", "NOT_APPLICABLE"}
)

# DATA_MODEL Evidence.source_type values used as fact source candidates
# (P3-1 task scope: FILE / MANIFEST / GIT_HISTORY / STATIC_ANALYSIS).
FACT_SOURCE_TYPES: frozenset[str] = frozenset(
    {"FILE", "MANIFEST", "GIT_HISTORY", "STATIC_ANALYSIS"}
)

# PROJECT_CONTEXT 7.4 decision 8 — version constants recorded per run.
ANALYZER_VERSION = "1.0.0"
EVALUATION_SCHEMA_VERSION = "1"


def validate_category(category: str) -> None:
    """Fast-fail on a category outside ``FACT_CATEGORIES`` (ValueError)."""
    if category not in FACT_CATEGORIES:
        raise ValueError(
            f"unknown fact category {category!r}; expected one of "
            f"{sorted(FACT_CATEGORIES)}"
        )


def validate_availability(availability: str) -> None:
    """Fast-fail on a value outside ``FACT_AVAILABILITY`` (ValueError)."""
    if availability not in FACT_AVAILABILITY:
        raise ValueError(
            f"unknown fact availability {availability!r}; expected one of "
            f"{sorted(FACT_AVAILABILITY)}"
        )


def validate_source_type(source_type: str) -> None:
    """Fast-fail on a value outside ``FACT_SOURCE_TYPES`` (ValueError)."""
    if source_type not in FACT_SOURCE_TYPES:
        raise ValueError(
            f"unknown fact source type {source_type!r}; expected one of "
            f"{sorted(FACT_SOURCE_TYPES)}"
        )


class AnalysisRun(Base):
    """One analysis execution against one repository (append-only history)."""

    __tablename__ = "analysis_runs"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    repository_id: Mapped[UUID] = mapped_column(ForeignKey("repositories.id"))
    status: Mapped[str] = mapped_column(String(32))
    commit_sha: Mapped[str | None] = mapped_column(String(40))
    analyzer_version: Mapped[str] = mapped_column(String(32))
    prompt_version: Mapped[str | None] = mapped_column(String(64))
    evaluation_schema_version: Mapped[str] = mapped_column(String(32))
    model_identifier: Mapped[str | None] = mapped_column(String(255))
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    error_summary: Mapped[str | None] = mapped_column(Text)


class RepositoryFact(Base):
    """A structured fact collected by the static analyzers for one run."""

    __tablename__ = "repository_facts"
    __table_args__ = (
        UniqueConstraint(
            "analysis_run_id",
            "category",
            "fact_key",
            name="uq_repository_facts_run_category_key",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    analysis_run_id: Mapped[UUID] = mapped_column(ForeignKey("analysis_runs.id"))
    category: Mapped[str] = mapped_column(String(32))
    fact_key: Mapped[str] = mapped_column(String(128))
    value_json: Mapped[str] = mapped_column(Text)
    availability: Mapped[str] = mapped_column(String(16))
    source_type: Mapped[str] = mapped_column(String(32))
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive)
