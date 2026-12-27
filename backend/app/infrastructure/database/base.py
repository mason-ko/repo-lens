"""Declarative base for RepoLens domain models (Phase 1-1).

SQLAlchemy 2.x style: a ``DeclarativeBase`` subclass (chosen over the legacy
``declarative_base()`` function — recorded in the Phase 1-1 implementer
report). Domain model modules import ``Base`` and register their tables on
``Base.metadata``; ``backend/alembic/env.py`` wires ``target_metadata`` to
it for autogenerate support.

``session.py`` is intentionally untouched: engine/session factories and the
declarative base are separate concerns (docs/ARCHITECTURE.md section 4 —
folders are a starting point; avoid over-layering).
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class carrying the shared ``MetaData`` for all domain models."""
