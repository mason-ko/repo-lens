"""Database infrastructure: SQLAlchemy engine/session (Phase 0-5).

The Alembic migration environment lives at ``backend/alembic`` with
``backend/alembic.ini`` (location convention recorded in the Phase 0-5
implementer report). Domain table schemas arrive in Phase 1 onward
(docs/DATA_MODEL.md); this package currently provides the connection
foundation only.
"""

from app.infrastructure.database.session import (
    build_engine,
    build_session_factory,
    resolve_database_url,
)

__all__ = ["build_engine", "build_session_factory", "resolve_database_url"]
