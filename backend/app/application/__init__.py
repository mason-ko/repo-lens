"""Application layer: services and jobs (docs/ARCHITECTURE.md section 4).

Subpackages are materialized by the phases that need them (section 4:
folders are a starting point; avoid over-layering). ``services`` was
materialized by Phase 1-1 (repository upsert); ``jobs`` follows in Phase 2
(ARCHITECTURE.md section 8 background job execution).
"""
