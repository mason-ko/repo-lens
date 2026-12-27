"""Repository upsert service (Phase 1-1).

Persists repository metadata keyed by ``(provider, external_id)``
(docs/DATA_MODEL.md section 2) so re-syncing an existing repository updates
the row in place instead of inserting a duplicate — the core logic behind the
DEVELOPMENT_PLAN Phase 1 criterion "재동기화 시 중복 레코드 생성 안 됨".

Conventions recorded for the Coordinator (AGENTS.md rule 7 — the task pinned
the ``last_synced_at``/``updated_at`` split; the rest are smallest-choice
decisions, adjustable on objection):

- ``last_synced_at`` is refreshed on **all three** outcomes: the sync itself
  happened, which is a fact even when no field changed.
- ``updated_at`` is refreshed **only when a compared field changed** — a pure
  re-sync must not look like an edit.
- One upsert is one committed transaction, so a later failure in a sync loop
  cannot roll back earlier repositories (MVP scale: a single account listing
  synced repository by repository).
- ``data`` maps ``Repository`` field names to values. ``provider`` and
  ``external_id`` are required; unknown keys are ignored so callers can pass
  payload-derived mappings (e.g. GitHub repository JSON subsets) without
  pre-filtering. Fields absent from ``data`` are left untouched on update.
- The three ``*_remote`` timestamp fields accept ``datetime`` or ISO 8601
  strings and are normalized to naive UTC (see ``utc_now_naive`` in
  ``app.domain.repositories.models``); naive datetimes are treated as already
  UTC. Non-nullable columns (``full_name``, ``name``, ``visibility``,
  ``html_url``, ``clone_url``) must be present when creating — the database
  rejects their absence.
"""

from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any, Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.repositories.models import Repository, utc_now_naive

UpsertResult = Literal["created", "updated", "unchanged"]

# Fields the service reads from/compares against ``data``. Identity
# (provider, external_id) and service-managed timestamps (id, last_synced_at,
# created_at, updated_at) are excluded from comparison.
_METADATA_FIELDS: tuple[str, ...] = (
    "full_name",
    "name",
    "description",
    "visibility",
    "html_url",
    "clone_url",
    "default_branch",
    "created_at_remote",
    "updated_at_remote",
    "last_commit_at_remote",
    "local_path",
)

# Remote timestamps arrive as datetime or ISO 8601 strings; stored as naive UTC.
_TIMESTAMP_FIELDS = frozenset(
    {"created_at_remote", "updated_at_remote", "last_commit_at_remote"}
)


def _to_utc_naive(value: str | datetime) -> datetime:
    """Normalize a remote timestamp (ISO 8601 string or datetime) to naive UTC."""
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if value.tzinfo is not None:
        value = value.astimezone(UTC).replace(tzinfo=None)
    return value


def _normalize(data: Mapping[str, Any]) -> dict[str, Any]:
    """Filter ``data`` to known fields; normalize remote timestamps to naive UTC."""
    normalized: dict[str, Any] = {}
    for key, value in data.items():
        if key in ("provider", "external_id"):
            normalized[key] = value
        elif key in _TIMESTAMP_FIELDS:
            normalized[key] = None if value is None else _to_utc_naive(value)
        elif key in _METADATA_FIELDS:
            normalized[key] = value
    return normalized


def upsert_repository(session: Session, data: Mapping[str, Any]) -> UpsertResult:
    """Create or update the ``Repository`` row described by ``data``.

    Looks the row up by ``(provider, external_id)``, compares the metadata
    fields present in ``data``, and returns ``"created"``, ``"updated"``, or
    ``"unchanged"``. ``last_synced_at`` is refreshed in all three outcomes;
    ``updated_at`` only when a field changed. The transaction is committed
    before returning.
    """
    normalized = _normalize(data)
    if "provider" not in normalized or "external_id" not in normalized:
        raise ValueError("upsert data must include 'provider' and 'external_id'")

    now = utc_now_naive()
    existing = session.scalar(
        select(Repository).where(
            Repository.provider == normalized["provider"],
            Repository.external_id == normalized["external_id"],
        )
    )

    if existing is None:
        session.add(
            Repository(
                **normalized,
                last_synced_at=now,
                created_at=now,
                updated_at=now,
            )
        )
        session.commit()
        return "created"

    changed = False
    for field in _METADATA_FIELDS:
        if field not in normalized:
            continue
        new_value = normalized[field]
        if getattr(existing, field) != new_value:
            setattr(existing, field, new_value)
            changed = True

    existing.last_synced_at = now
    if changed:
        existing.updated_at = now
    session.commit()
    return "updated" if changed else "unchanged"
