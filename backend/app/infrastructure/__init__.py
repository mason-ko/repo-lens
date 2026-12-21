"""Infrastructure adapters (docs/ARCHITECTURE.md section 4).

Subpackages are materialized by the phases that need them
(section 4: folders are a starting point; avoid over-layering).
``database`` was materialized by Phase 0-5 (SQLAlchemy engine/session);
the remaining subpackages (github, git, filesystem, llm, analyzers)
follow in their own phases.
"""
