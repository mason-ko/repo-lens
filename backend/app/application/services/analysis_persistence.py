"""Analysis persistence helpers (Phase 3-1).

Thin application-layer helpers over the analysis domain models
(``app.domain.analysis.models``): ``create_analysis_run``,
``finish_analysis_run``, and ``upsert_fact``. The per-call commit
convention mirrors P1-1 ``repository_upsert`` — one helper call is one
committed transaction, so a later failure in the analysis pipeline cannot
roll back earlier runs or facts (PROJECT_CONTEXT 7.4 decision 6:
synchronous execution, per-fact isolation).

Worker decisions recorded for the Coordinator (P3-1 report; smallest
reasonable choices on objection):

- ``finish_analysis_run`` transitions **only from ``RUNNING``** to a
  terminal status (spec: "no indiscriminate transitions outside RUNNING").
  A run that has not started (``PENDING``) or already finished cannot be
  re-finished; both raise ``ValueError``. The synchronous MVP flow creates
  the run with ``status="RUNNING"`` and finishes it once analysis ends.
- ``create_analysis_run`` validates ``status`` against ``RUN_STATUSES``
  (fast-fail ``ValueError``) — the enum discipline of 7.4 decision 6 lives
  in the app layer, not the schema (generous columns, no CHECK).
- ``commit_sha`` is passed through unvalidated (nullable per the
  Coordinator ruling; format checking belongs to the git-history
  collection in P3-3, which produces the value).
- ``upsert_fact`` always returns ``"created"`` or ``"updated"`` — there is
  no ``"unchanged"`` outcome (unlike the repository upsert): a fact
  re-collected in the same run always refreshes ``collected_at``.
- Foreign keys are enforced by the database, not by app-level existence
  checks. Note: SQLite does not enable ``PRAGMA foreign_keys`` by default
  and ``build_engine`` does not set it (P0-5 infrastructure, no-contact
  here) — tests enable it per-engine; production enforcement is a
  recorded limitation for a later infrastructure decision.
"""

import json
from typing import Any, Literal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.analysis.models import (
    ANALYZER_VERSION,
    EVALUATION_SCHEMA_VERSION,
    RUN_STATUSES,
    TERMINAL_RUN_STATUSES,
    AnalysisRun,
    RepositoryFact,
    validate_availability,
    validate_category,
    validate_source_type,
)
from app.domain.repositories.models import utc_now_naive

UpsertFactResult = Literal["created", "updated"]


def create_analysis_run(
    session: Session,
    repository_id: UUID,
    *,
    commit_sha: str | None = None,
    status: str = "PENDING",
) -> AnalysisRun:
    """Create and commit a new ``AnalysisRun`` row; return it.

    ``started_at`` is set to now (naive UTC); ``analyzer_version`` and
    ``evaluation_schema_version`` are injected from the module constants
    (PROJECT_CONTEXT 7.4 decision 8). ``prompt_version`` and
    ``model_identifier`` stay NULL until the evaluation phase. ``commit_sha``
    may be None (Coordinator ruling — nullable by design). The transaction
    is committed before returning.
    """
    if status not in RUN_STATUSES:
        raise ValueError(
            f"unknown run status {status!r}; expected one of {sorted(RUN_STATUSES)}"
        )

    run = AnalysisRun(
        repository_id=repository_id,
        status=status,
        commit_sha=commit_sha,
        analyzer_version=ANALYZER_VERSION,
        evaluation_schema_version=EVALUATION_SCHEMA_VERSION,
        started_at=utc_now_naive(),
    )
    session.add(run)
    session.commit()
    return run


def finish_analysis_run(
    session: Session,
    run: AnalysisRun,
    status: str,
    *,
    error_summary: str | None = None,
) -> AnalysisRun:
    """Transition a ``RUNNING`` run to a terminal status and commit.

    Sets ``completed_at`` to now (naive UTC) and stores ``error_summary``
    (expected on ``FAILED`` / ``PARTIALLY_SUCCEEDED`` per 7.4 decision 6;
    presence is not enforced here — the caller owns the message).
    Transitions from any non-``RUNNING`` status, and targets outside
    ``TERMINAL_RUN_STATUSES``, raise ``ValueError`` (no indiscriminate
    transitions). The transaction is committed before returning.
    """
    if run.status != "RUNNING":
        raise ValueError(
            f"finish_analysis_run requires a RUNNING run, got {run.status!r}"
        )
    if status not in TERMINAL_RUN_STATUSES:
        raise ValueError(
            f"finish target {status!r} is not terminal; expected one of "
            f"{sorted(TERMINAL_RUN_STATUSES)}"
        )

    run.status = status
    run.completed_at = utc_now_naive()
    run.error_summary = error_summary
    session.commit()
    return run


def upsert_fact(
    session: Session,
    run_id: UUID,
    category: str,
    fact_key: str,
    value: Any,
    availability: str,
    source_type: str,
) -> UpsertFactResult:
    """Create or update the fact keyed ``(run_id, category, fact_key)``.

    ``value`` is JSON-serialized into ``value_json`` (Text); ``category``,
    ``availability``, and ``source_type`` are validated against the domain
    constants first (fast-fail ``ValueError`` — P1-1 upsert convention).
    ``collected_at`` is refreshed to now (naive UTC) in both outcomes. The
    transaction is committed before returning ``"created"`` or
    ``"updated"``.
    """
    validate_category(category)
    validate_availability(availability)
    validate_source_type(source_type)

    now = utc_now_naive()
    existing = session.scalar(
        select(RepositoryFact).where(
            RepositoryFact.analysis_run_id == run_id,
            RepositoryFact.category == category,
            RepositoryFact.fact_key == fact_key,
        )
    )

    if existing is None:
        session.add(
            RepositoryFact(
                analysis_run_id=run_id,
                category=category,
                fact_key=fact_key,
                value_json=json.dumps(value),
                availability=availability,
                source_type=source_type,
                collected_at=now,
            )
        )
        session.commit()
        return "created"

    existing.value_json = json.dumps(value)
    existing.availability = availability
    existing.source_type = source_type
    existing.collected_at = now
    session.commit()
    return "updated"
