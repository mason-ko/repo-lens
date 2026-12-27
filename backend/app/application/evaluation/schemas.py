"""LLM evaluation output schema (Phase 5-3).

DEVELOPMENT_PLAN Phase 5 task 6. Pydantic models that validate the
structured JSON an LLM returns for one repository evaluation
(ARCHITECTURE.md section 6 — the LLM output contract: criterion, score or
grade, reasoning, evidence_ids, confidence_label, limitations,
missing_information).

Design points (ARCHITECTURE.md section 6 / design contract):

- ``score`` is ``int | None``: ``None`` expresses a *deferred judgement*
  (insufficient evidence — AGENTS.md: missing data is not a negative fact;
  the score is omitted rather than fabricated).
- ``confidence_label`` is the three-level vocabulary ``high``/``medium``/
  ``low`` (ARCHITECTURE.md section 6). Quality stays separate from
  confidence — the score never encodes confidence.
- ``evidence_ids`` requires at least one entry: an evaluation without
  grounded evidence is rejected outright (no unevidenced claims —
  AGENTS.md: every major evaluation claim must cite valid Evidence IDs).
- ``limitations`` / ``missing_information`` default to empty lists
  (optional fields).

Security discipline (ARCHITECTURE.md section 10): the score range is
bounded (``ge=0, le=100``) so anomalous scores are rejected, and the
required/non-empty checks fast-fail malformed output. Evidence-ID
*reference* validation — existence plus Repository/AnalysisRun isolation —
lives in ``validation.py``; this module only checks output shape.
"""

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class EvaluationCriterion(BaseModel):
    """A single evaluation item produced by the LLM."""

    criterion: str = Field(
        ...,
        description="Evaluation item name (e.g. 'technical_depth', 'documentation')",
    )
    score: int | None = Field(
        None,
        ge=0,
        le=100,
        description="0-100 score, or None for a deferred judgement",
    )
    reasoning: str = Field(..., description="Explanation of the judgement")
    evidence_ids: list[str] = Field(
        ..., description="Evidence IDs this evaluation references"
    )
    confidence_label: Literal["high", "medium", "low"] = Field(
        ..., description="Confidence label"
    )
    limitations: list[str] = Field(
        default_factory=list, description="Limitations of the evaluation"
    )
    missing_information: list[str] = Field(
        default_factory=list, description="Information that was missing"
    )

    @field_validator("criterion")
    @classmethod
    def criterion_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("criterion cannot be empty")
        return v

    @field_validator("reasoning")
    @classmethod
    def reasoning_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("reasoning cannot be empty")
        return v

    @field_validator("evidence_ids")
    @classmethod
    def evidence_ids_not_empty(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("at least one evidence_id is required")
        return v


class EvaluationResult(BaseModel):
    """The full LLM evaluation output (several criteria)."""

    evaluations: list[EvaluationCriterion] = Field(
        ..., description="Per-criterion evaluation results"
    )

    @field_validator("evaluations")
    @classmethod
    def evaluations_not_empty(
        cls, v: list[EvaluationCriterion]
    ) -> list[EvaluationCriterion]:
        if not v:
            raise ValueError("at least one evaluation is required")
        return v


__all__ = ["EvaluationCriterion", "EvaluationResult"]
