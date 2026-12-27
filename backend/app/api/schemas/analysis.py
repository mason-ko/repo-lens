"""Analysis read API schemas (Phase 7-1).

Wire contract for the analysis read endpoints (P7-1 ruling R-A2/R-A3;
ARCHITECTURE section 9 dashboard-first read surface) — do not drift; the
full contract text (Korean body — the P7-4 frontend porting target) lives
in ``app/api/routes/analysis.py``:

```text
GET /repositories/{repository_id} -> RepositoryOut (the P1 shape reused)
GET /repositories/{repository_id}/analysis-runs
    -> {"items": [AnalysisRunOut], "count": <int>}
GET /analysis-runs/{run_id} -> AnalysisRunOut
GET /analysis-runs/{run_id}/facts
    -> {"items": [RunFactOut], "count": <int>}
```

Serialization decisions recorded in the Phase 7-1 implementer report:

- ``id``/``repository_id`` are typed ``str``: the opaque-string discipline
  of the P4-3 ``EvidenceOut`` (7.5 decision 4 — ids are server-issued
  UUID4s that clients treat as opaque, and a malformed id is
  indistinguishable from an unknown one at the route). Pydantic emits
  them as uuid-form strings — the same wire form as the P1
  ``RepositoryOut`` ``UUID``; the difference is internal typing only.
- ``status``/``category``/``availability``/``source_type`` are ``Literal``
  mirrors of the domain constants (``RUN_STATUSES``, ``FACT_CATEGORIES``,
  ``FACT_AVAILABILITY``, ``FACT_SOURCE_TYPES``) exactly as the
  ``EvidenceOut`` Literals mirror theirs — test-pinned against drift.
  The database schema stays generous (no CHECK constraints — the
  app-layer-constants decision cited in the domain docstrings); the API
  contract pins the vocabulary. ``RUN_STATUSES`` excludes ``CANCELLED``
  (unused in the MVP) and the mirror follows suit.
- ``value`` (``RunFactOut``) is the server-parsed ``value_json`` (the
  analyzer always records valid JSON — dict/list/scalar; a corrupted
  value is a 500 at the route, never a leaked fragment). Availability
  discipline (§7.4 decision 3): the value passes through verbatim — an
  ``ABSENT``/``UNKNOWN`` row's value is never transformed into a
  negative fact.
- ``AnalysisRunOut`` serves both the detail and the list endpoint (the
  list returns every field — MVP simplification, ruling R-A3).
- Timestamps are ``datetime`` serialized as ISO 8601 strings (the
  project-wide naive-UTC convention, Phase 1-1).
"""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

# RUN_STATUSES values (PROJECT_CONTEXT 7.4 decision 6 enum subset —
# mirrors ``app.domain.analysis.models.RUN_STATUSES``, test-pinned;
# CANCELLED is intentionally absent, unused in the MVP).
RunStatusLiteral = Literal[
    "PENDING",
    "RUNNING",
    "SUCCEEDED",
    "PARTIALLY_SUCCEEDED",
    "FAILED",
]

# FACT_CATEGORIES values (7.4 decision 7 — mirrors
# ``app.domain.analysis.models.FACT_CATEGORIES``, test-pinned).
FactCategoryLiteral = Literal[
    "structure",
    "languages",
    "manifest",
    "dependencies",
    "documentation",
    "testing",
    "ci",
    "git",
    "size",
]

# FACT_AVAILABILITY values (DATA_MODEL RepositoryFact.availability —
# mirrors ``app.domain.analysis.models.FACT_AVAILABILITY``, test-pinned).
FactAvailabilityLiteral = Literal["PRESENT", "ABSENT", "UNKNOWN", "NOT_APPLICABLE"]

# FACT_SOURCE_TYPES values (P3-1 task scope — mirrors
# ``app.domain.analysis.models.FACT_SOURCE_TYPES``, test-pinned).
FactSourceTypeLiteral = Literal["FILE", "MANIFEST", "GIT_HISTORY", "STATIC_ANALYSIS"]


class AnalysisRunOut(BaseModel):
    """One AnalysisRun row as exposed by the run detail and run list endpoints.

    The 11 DATA_MODEL AnalysisRun fields (``domain/analysis/models.py``
    :117-132) serialize in full — ``repository_id`` included for the
    screen join (ruling R-A2.3). Shared by ``GET /analysis-runs/{run_id}``
    and ``GET /repositories/{repository_id}/analysis-runs`` (the list
    returns every field — MVP simplification, ruling R-A3). Ids are
    opaque strings (the P4-3 EvidenceOut discipline — 7.5 decision 4).
    """

    id: str
    repository_id: str
    status: RunStatusLiteral
    commit_sha: str | None
    analyzer_version: str
    prompt_version: str | None
    evaluation_schema_version: str
    model_identifier: str | None
    started_at: datetime
    completed_at: datetime | None
    error_summary: str | None


class RunFactOut(BaseModel):
    """One RepositoryFact row as exposed by ``GET /analysis-runs/{run_id}/facts``.

    ``value`` is the server-parsed ``value_json`` (dict/list/scalar —
    §7.4 decision 3 availability discipline: an ``ABSENT``/``UNKNOWN``
    row's value passes through verbatim, never transformed into a
    negative fact). ``collected_at`` is ISO 8601 (naive-UTC convention,
    Phase 1-1).
    """

    category: FactCategoryLiteral
    fact_key: str
    value: Any
    availability: FactAvailabilityLiteral
    source_type: FactSourceTypeLiteral
    collected_at: datetime


class AnalysisRunListResponse(BaseModel):
    """``GET /repositories/{repository_id}/analysis-runs`` 200 body.

    Mirrors the P1 list envelope shape (``{"items": [...], "count":
    <int>}``); no pagination (MVP — ruling R-A2.2), so ``count`` is
    ``len(items)``.
    """

    items: list[AnalysisRunOut]
    count: int


class RunFactListResponse(BaseModel):
    """``GET /analysis-runs/{run_id}/facts`` 200 body (same envelope).

    Facts are ordered ``(category, fact_key)`` ascending at the route
    (deterministic grouping — ruling R-A2.4); ``count`` is ``len(items)``.
    """

    items: list[RunFactOut]
    count: int
