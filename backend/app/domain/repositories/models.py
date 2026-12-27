"""Repository domain model (docs/DATA_MODEL.md section 2).

Field-for-field correspondence with the design document (task P1-1 scope):
``id``, ``provider``, ``external_id``, ``full_name``, ``name``, ``description``,
``visibility``, ``html_url``, ``clone_url``, ``default_branch``,
``created_at_remote``, ``updated_at_remote``, ``last_commit_at_remote``,
``local_path``, ``last_synced_at``, ``created_at``, ``updated_at``; unique
``(provider, external_id)``. Nullable columns follow the P1-1 task scope
(``description``, ``default_branch``, the three ``*_remote`` timestamps,
``local_path``).

Conventions recorded for the Coordinator (AGENTS.md rule 7 — no prior
convention existed; smallest reasonable choice):

- **Timestamps are naive UTC.** ``utc_now_naive()`` is the single clock
  helper; SQLite has no timezone-aware storage, and one convention keeps
  comparisons stable. Remote timestamps are normalized to the same form by
  the upsert service before they reach these columns.
- **``updated_at`` has no ``onupdate``.** The upsert service refreshes
  ``last_synced_at`` on every sync but ``updated_at`` only when a field
  changed; a column-level ``onupdate`` would fire on the ``last_synced_at``
  -only UPDATE and break that semantics.
- **String lengths are conventional generous bounds** (SQLite does not
  enforce VARCHAR length); recorded in the Phase 1-1 report.
- ``Base`` lives in ``app.infrastructure.database.base`` per the P1-1 task
  scope; domain importing the infrastructure declarative base is the
  pragmatic modular-monolith reading of ARCHITECTURE.md section 4 (folders
  are a starting point; avoid over-layering).
"""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base


def utc_now_naive() -> datetime:
    """Current time as naive UTC — the project-wide timestamp convention."""
    return datetime.now(UTC).replace(tzinfo=None)


class Repository(Base):
    """A repository tracked for analysis; current identity + latest metadata."""

    __tablename__ = "repositories"
    __table_args__ = (
        UniqueConstraint(
            "provider",
            "external_id",
            name="uq_repositories_provider_external_id",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    provider: Mapped[str] = mapped_column(String(32))
    external_id: Mapped[str] = mapped_column(String(64))
    full_name: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    visibility: Mapped[str] = mapped_column(String(16))
    html_url: Mapped[str] = mapped_column(String(512))
    clone_url: Mapped[str] = mapped_column(String(512))
    default_branch: Mapped[str | None] = mapped_column(String(255))
    created_at_remote: Mapped[datetime | None] = mapped_column(DateTime)
    updated_at_remote: Mapped[datetime | None] = mapped_column(DateTime)
    last_commit_at_remote: Mapped[datetime | None] = mapped_column(DateTime)
    local_path: Mapped[str | None] = mapped_column(String(1024))
    last_synced_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive)
