"""Evidence API schemas (Phase 4-3).

Wire contract for the Evidence lookup and validate endpoints
(PROJECT_CONTEXT 7.5 decision 10; DEVELOPMENT_PLAN Phase 4 tasks 7-8) —
do not drift:

```text
GET /analysis-runs/{run_id}/evidence
    Query: category (optional — one of the 9 fact categories),
           source_type (optional — one of the 5 evidence source types),
           offset (int >= 0, default 0),
           limit (int 1..200, default 100)
    200 -> {"items": [EvidenceOut], "count": <int>}
    EvidenceOut: the 12 DATA_MODEL Evidence fields (:72-83) —
        id(string, opaque), analysis_run_id(string, opaque),
        repository_id(string, opaque), category(string),
        source_type("GITHUB_METADATA"|"GIT_HISTORY"|"FILE"|"MANIFEST"|
                    "STATIC_ANALYSIS"),
        source_path(string|null), locator_json(object|null),
        observation(string), excerpt(string|null),
        content_hash(string|null), collected_at(string ISO8601),
        validity_status("VALID"|"STALE"|"UNAVAILABLE")
    - run_id is an opaque path parameter: a malformed or unknown run id
      -> 404 (no format enforcement — the 404 is the defense, decision 4);
      evidence never mixes across analysis runs (DATA_MODEL :127).
    - filters outside the domain constant subsets -> 422 (pydantic
      Literal mirrors); limit outside 1..200 or offset < 0 -> 422
      (pydantic Query bounds — this is also where SQLite's negative-LIMIT
      semantics are blocked, the P4-1 handover note).
    - count = the total rows matching the run scope + filters BEFORE
      offset/limit are applied (the pagination signal; len(items) <=
      limit) — recorded in the Phase 4-3 implementer report.

POST /evidence/{evidence_id}/validate
    200 -> {"evidence_id": string, "validity_status": <after re-check>,
            "reason": string}
    - evidence_id is an opaque path parameter: malformed or unknown id
      -> 404 (decision 4; the P4-1 handover maps the persistence
      helper's unknown-id failure to 404 at the API layer).
    - validity_status is the post-recheck state (7.5 decision 7
      lifecycle); reason is fixed-vocabulary text — never repository
      content, never a token (AGENTS.md safety).
    - the only write is the validity_status transition (decision 10 —
      GitHub writes remain forbidden in the MVP; Evidence content is
      immutable).
```

Serialization decisions recorded in the Phase 4-3 implementer report:

- ``id``/``analysis_run_id``/``repository_id`` are typed ``str``: the task
  pins "id는 opaque 문자열 — 결정 4" (ids are server-issued UUID4s that
  clients treat as opaque). The P1 ``RepositoryOut`` typed its id
  ``UUID``; here the opaque-string discipline of decision 4 wins, and the
  route converts (``str(row.id)``).
- ``source_type``/``validity_status``/the query ``category`` Literal mirror
  the domain constants (``EVIDENCE_SOURCE_TYPES``,
  ``EVIDENCE_VALIDITY_STATUSES``, ``FACT_CATEGORIES``) exactly as
  ``VisibilityLiteral`` mirrors the connector enum — the API schema stays
  independent of the domain import; test-pinned against the constants for
  drift. ``category`` on the output side is typed ``str`` (the fact
  vocabulary is shared with facts, 7.5 decision 3; the 9-value Literal
  guards the request filter).
- ``locator_json`` is a JSON object or null (DATA_MODEL :78);
  ``collected_at`` is a ``datetime`` serialized as an ISO 8601 string
  (project-wide naive-UTC convention, Phase 1-1).
"""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

# DATA_MODEL :76 Evidence.source_type values — mirrors
# ``app.domain.evidence.models.EVIDENCE_SOURCE_TYPES`` (test-pinned).
EvidenceSourceTypeLiteral = Literal[
    "GITHUB_METADATA",
    "GIT_HISTORY",
    "FILE",
    "MANIFEST",
    "STATIC_ANALYSIS",
]

# 7.5 decision 3 fact categories — mirrors
# ``app.domain.analysis.models.FACT_CATEGORIES`` (test-pinned). Used for
# the lookup request filter.
EvidenceCategoryLiteral = Literal[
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

# DATA_MODEL :83 Evidence.validity_status values — mirrors
# ``app.domain.evidence.models.EVIDENCE_VALIDITY_STATUSES`` (test-pinned).
EvidenceValidityStatusLiteral = Literal["VALID", "STALE", "UNAVAILABLE"]


class EvidenceOut(BaseModel):
    """One Evidence row as exposed by ``GET /analysis-runs/{run_id}/evidence``.

    The 12 DATA_MODEL fields (:72-83) serialize in full — the lookup is the
    evidence ledger's read surface. Ids are opaque strings (7.5 decision 4:
    server-issued UUID4, clients never forge or supply them).
    """

    id: str
    analysis_run_id: str
    repository_id: str
    category: str
    source_type: EvidenceSourceTypeLiteral
    source_path: str | None
    locator_json: dict[str, Any] | None
    observation: str
    excerpt: str | None
    content_hash: str | None
    collected_at: datetime
    validity_status: EvidenceValidityStatusLiteral


class EvidenceListResponse(BaseModel):
    """``GET /analysis-runs/{run_id}/evidence`` 200 body.

    Mirrors the P1 list envelope shape (``{"items": [...], "count":
    <int>}``); ``count`` adapts to pagination as the total matching the
    run scope + filters before ``offset``/``limit`` (recorded in the
    Phase 4-3 implementer report).
    """

    items: list[EvidenceOut]
    count: int


class EvidenceValidateResponse(BaseModel):
    """``POST /evidence/{evidence_id}/validate`` 200 body.

    ``validity_status`` is the state after the re-check (7.5 decision 7
    lifecycle — a maintained state is returned unchanged); ``reason`` is
    the fixed-vocabulary explanation of the outcome (never repository
    content or a token — AGENTS.md safety).
    """

    evidence_id: str
    validity_status: EvidenceValidityStatusLiteral
    reason: str
