"""LLM purpose-similarity output schema (Phase 8-3).

DEVELOPMENT_PLAN Phase 8 tasks 4-5 (LLM semantic similarity evaluation).
The Pydantic model validating the structured JSON an LLM returns for one
repository-pair purpose-similarity judgement - a **single-dimension output
model** (one call = one dimension; the ``EvaluationResult.evaluations`` list
pattern is not needed). The relation type is never LLM output: it is the
fixed product constant ``PURPOSE_SIMILARITY`` (``execution.py``), applied at
the P8-4 mapping boundary (R-83.4 - the criterion-vocabulary validation
pattern adapted: this wave generates exactly one dimension).

Design points (evaluation ``schemas.py`` mirror + R-83.3):

- ``score`` is ``int | None``: ``None`` expresses a *deferred judgement*
  (insufficient evidence - the score is omitted and never fabricated;
  ``has_deferred_judgement`` vocabulary mirror - AGENTS.md "missing data is
  not a negative fact"). Quality stays separate from confidence - the score
  never encodes confidence (ARCHITECTURE.md section 6).
- ``explanation`` (not the evaluation pipeline's ``reasoning`` vocabulary):
  the persisted column is ``RepositoryRelation.explanation`` (DATA_MODEL
  :148 NOT NULL - P8-1 8-field measurement) and the P8-2 result struct field
  is ``explanation`` (``ComparisonDimensionResult``) - the field name aligns
  with the storage boundary so the P8-4 mapping is direct. Recorded as a
  worker decision (the spec leaves the naming to the worker).
- ``confidence_label`` is the three-level vocabulary ``high``/``medium``/
  ``low`` and is **not persisted** (``RepositoryRelation`` has no column
  for it - P8-1 measurement); it is a validation/UI signal only.
- ``evidence_ids`` requires at least one entry **even when deferred** (an
  unevidenced deferral is rejected too - the citation must show the
  insufficiency; evaluation :76-81 mirror).
- ``limitations`` / ``missing_information`` default to empty lists
  (optional fields).
- ``extra="forbid"`` is **not** set (R1 - the Pydantic default ignore is
  kept; PROJECT_CONTEXT 7.6 decision 5 mirror, still deferred).

Security discipline (ARCHITECTURE.md section 10): the score range is
bounded (``ge=0, le=100``) so anomalous scores are rejected, and the
required/non-empty checks fast-fail malformed output. Evidence-ID
*reference* validation - existence plus pair/side attribution - lives in
``validation.py``; this module only checks output shape. ``explanation`` is
data: the P8-6 UI renders it text-only (no markup interpretation).
"""

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class PurposeSimilarityResult(BaseModel):
    """The LLM's purpose-similarity judgement for one repository pair."""

    score: int | None = Field(
        None,
        ge=0,
        le=100,
        description="0-100 score, or None for a deferred judgement",
    )
    explanation: str = Field(
        ...,
        description="Explanation of the similarity judgement (stored verbatim)",
    )
    evidence_ids: list[str] = Field(
        ...,
        description="Evidence IDs this judgement references (both sides' grounding)",
    )
    confidence_label: Literal["high", "medium", "low"] = Field(
        ...,
        description="Confidence label (validation/UI signal - not persisted)",
    )
    limitations: list[str] = Field(
        default_factory=list,
        description="Limitations of the comparison",
    )
    missing_information: list[str] = Field(
        default_factory=list,
        description="Information that was missing",
    )

    @field_validator("explanation")
    @classmethod
    def explanation_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("explanation cannot be empty")
        return v

    @field_validator("evidence_ids")
    @classmethod
    def evidence_ids_not_empty(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("at least one evidence_id is required")
        return v


__all__ = ["PurposeSimilarityResult"]
