"""Re-evaluation trigger API schemas (Phase 7-3).

Wire contract for the re-evaluation trigger (P7-3 ruling R-D2;
DEVELOPMENT_PLAN Phase 7 task "분석 진행 상태" :191 — the re-evaluation
trigger is a user action; §7.6 decision 1 carryover: the trigger API
lands in Phase 7) — do not drift; the full contract text (Korean body —
the P7-4 frontend porting target) lives in ``app/api/routes/
reevaluation.py``:

```text
POST /repositories/{repository_id}/reevaluation
    -> {"run": AnalysisRunOut, "evaluations_count": <int>,
        "recommendation": RecommendationOut | null}
```

Schema reuse (ruling R-D2 — the shared schemas locations):
``AnalysisRunOut`` is imported from ``app.api.schemas.analysis`` (P7-1)
and ``RecommendationOut`` from ``app.api.schemas.evaluation`` (P7-2);
this module defines only the envelope. Serialization decisions recorded
in the Phase 7-3 implementer report:

- **Synchronous execution** (P3-4 convention — the trigger is a user
  action; a RUNNING intermediate state is observable through the run-list
  fallback endpoint ``GET /repositories/{repository_id}/analysis-runs``).
- ``recommendation`` is the synthesis result (ruling R-S4.7 — the Phase
  7 trigger composes the idempotent ``generate_recommendation`` for the
  NEW run): ``null`` when the run has no grounding (a FAILED run
  honestly skips — a state, not an error; the availability philosophy
  mirror, "결측은 부정 사실 아님").
- ``evaluations_count`` is ``len(list_evaluations(run))`` — the service
  passthrough count, no re-invention at the route.
- A FAILED run (analysis failure) is **not an error**: 200 with
  ``run.status="FAILED"`` + ``evaluations_count=0`` +
  ``recommendation=null`` (honest state — the P5-5 skip contract; the
  run keeps its analysis-phase terminal status).
- Timestamps inside the reused schemas follow their own modules
  (ISO 8601 strings, the project-wide naive-UTC convention, Phase 1-1).
"""

from pydantic import BaseModel

from app.api.schemas.analysis import AnalysisRunOut
from app.api.schemas.evaluation import RecommendationOut


class ReevaluationResponse(BaseModel):
    """``POST /repositories/{repository_id}/reevaluation`` 200 body.

    The synchronous trigger result (ruling R-D2): the new run
    (``AnalysisRunOut`` — the P7-1 shape reused), its evaluation count
    (service passthrough), and the synthesized recommendation
    (``RecommendationOut`` — the P7-2 shape reused; ``null`` without
    grounding, a state not an error). Error states are NOT modeled here:
    the gate 409s, the repository 404, and the pipeline/synthesis 502s
    are fixed-message refusals outside the 200 envelope (the route
    docstring is the contract).
    """

    run: AnalysisRunOut
    evaluations_count: int
    recommendation: RecommendationOut | None
