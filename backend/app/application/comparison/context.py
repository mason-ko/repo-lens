"""Comparison context builder (Phase 8-3).

Turns the two repositories' metadata, their documentation facts, and the
per-side grounding sets into the *bounded-size structured JSON context* the
LLM compares (R-83.6 - the ``evaluation/context.py`` section mirror). This
module is input-preparation infrastructure only: the prompt templates
(``prompts.py``), the strict output schema (``schemas.py``), and the
pair-aware reference validation (``validation.py``) are the sibling
modules; the grounding precondition lives in ``execution.py`` (the spec's
flow lists it as a step before the context - worker decision).

Sections (evaluation mirror, pair-adapted):

- ``repository_a`` / ``repository_b``: metadata - the ``_repository_section``
  field mirror (``full_name``/``description``/``visibility``/
  ``default_branch``/``provider``/``created_at``/``updated_at``). Option A
  "no invention" (evaluation context.py :124-140 precedent): a ``None``
  description passes through as ``None`` - never fabricated.
- ``documentation_a`` / ``documentation_b``: the readme/license presence
  summary (``has_readme``/``has_license`` - PRESENT/ABSENT determination
  discipline mirror; ``UNKNOWN``/missing yields ``None``, never a
  fabricated negative) plus ``truncated_facts`` - the P8-2 truncation
  disclosure carried over (a ``partial`` documentation fact marks a
  truncated-scan limitation; the list is empty when no truncation signal).
- ``evidence``: both sides' grounding (the R-83.4 ruling set -
  documentation-category VALID rows, presented side-labeled), per side
  ``id``-ascending and capped at ``MAX_EVIDENCE_ITEMS`` (side A block then
  side B block). The cap is **per side** (worker decision): a global
  id-ascending cap could starve one side entirely (UUID order is
  side-agnostic), while a per-side cap bounds each side exactly as the
  evaluation pipeline bounds one repository's evidence.
- ``limits``: the caps that actually apply (evaluation limits-block
  precedent - only ``max_evidence_items`` binds this context; the
  documentation summary aggregates a fixed two-key vocabulary).

Side symmetry (R-83.6): A/B treatment is deterministic and independent of
input order (per-side id-ascending sort; the set-like aggregation over a
fixed fact-key vocabulary). The same inputs always produce the same
context dictionary.

Fact representation note (evaluation mirror): ``value_json`` is the
persisted JSON text written by ``upsert_fact``; the server-written JSON is
trusted - a parse failure is a data-integrity bug that should surface, not
be masked (evaluation context.py :26-28 precedent). The P8-2 policy's
defensive parsing is the deterministic-policy contract, not this
input-preparation layer's (worker decision).

Security discipline (ARCHITECTURE.md section 10): the context carries
repository *metadata* and analyzer-generated *observation* summaries -
never raw source code or file content. The Evidence ``excerpt`` (a file
excerpt) and ``content_hash`` fields are deliberately excluded from the
evidence section (the evaluation exclusion is pinned by test - mirrored
here by test).
"""

import json
from collections.abc import Sequence
from datetime import datetime
from typing import Any, Final

from app.application.comparison.validation import SIDE_A, SIDE_B
from app.application.evaluation.limits import MAX_EVIDENCE_ITEMS
from app.domain.analysis.models import RepositoryFact
from app.domain.evidence.models import Evidence
from app.domain.repositories.models import Repository

# --- pinned literals (restated, not imported) ---------------------------------
# Mirrors the evaluation-context / P8-2-policy restatement precedent: the
# originals are pinned by the detector/orchestration tests, so a drift would
# fail there. Importing from ``app.application.services`` would drag a
# session/logging-carrying module into this layer.
_PRESENT: Final = "PRESENT"
_ABSENT: Final = "ABSENT"

_DOCUMENTATION_CATEGORY: Final = "documentation"
_README_FACT_KEY: Final = "readme"
_LICENSE_FACT_KEY: Final = "license"


def _iso(value: datetime | None) -> str | None:
    """ISO 8601 string for a naive-UTC timestamp; ``None`` stays ``None``."""
    return value.isoformat() if value is not None else None


def _repository_section(repository: Repository) -> dict[str, Any]:
    """Repository metadata - the ``_repository_section`` field mirror.

    Only fields that exist on the ``Repository`` model (Option A - no
    invention; evaluation context.py :124-140 precedent). ``description``
    and ``default_branch`` are nullable and pass through as ``None``.
    """
    return {
        "full_name": repository.full_name,
        "description": repository.description,
        "visibility": repository.visibility,
        "default_branch": repository.default_branch,
        "provider": repository.provider,
        "created_at": _iso(repository.created_at),
        "updated_at": _iso(repository.updated_at),
    }


def _documentation_summary(facts: Sequence[RepositoryFact]) -> dict[str, Any]:
    """One side's documentation presence summary + truncation disclosure.

    ``has_readme`` / ``has_license`` follow the evaluation determination
    discipline: a ``PRESENT``/``ABSENT`` fact yields its meaningful value
    (paths non-empty or empty - ``ABSENT`` is the definitive negative),
    while ``UNKNOWN``/missing yields ``None`` (a collection failure or
    non-applicability is never turned into a negative fact).

    ``truncated_facts`` lists (sorted) the documentation fact keys whose
    value carries ``partial: true`` - the truncated-scan disclosure P8-2
    carries over (a partial determination is a limitation of the scan, not
    a fact about the repository).
    """
    doc_facts = [fact for fact in facts if fact.category == _DOCUMENTATION_CATEGORY]
    by_key = {fact.fact_key: fact for fact in doc_facts}

    def _presence(fact_key: str) -> bool | None:
        fact = by_key.get(fact_key)
        if fact is None or fact.availability not in (_PRESENT, _ABSENT):
            return None
        return len(json.loads(fact.value_json).get("paths", [])) > 0

    truncated = sorted(
        fact.fact_key
        for fact in doc_facts
        if json.loads(fact.value_json).get("partial") is True
    )
    return {
        "has_readme": _presence(_README_FACT_KEY),
        "has_license": _presence(_LICENSE_FACT_KEY),
        "truncated_facts": truncated,
    }


def _evidence_side_section(
    grounding: Sequence[Evidence], side: str
) -> list[dict[str, Any]]:
    """One side's grounding rows: ``id``-ascending, capped, side-labeled.

    Only the contract fields are included (``side``, ``id``, ``category``,
    ``source_type``, ``source_path``, ``observation``, ``locator`` - the
    evaluation evidence-section mirror plus the side label). The ``excerpt``
    (a raw file excerpt) and ``content_hash`` are excluded - the context
    must not carry source code (ARCHITECTURE section 10; pinned by test).
    ``locator`` is the model's ``locator_json``.
    """
    ordered = sorted(grounding, key=lambda item: item.id)
    return [
        {
            "side": side,
            "id": str(item.id),
            "category": item.category,
            "source_type": item.source_type,
            "source_path": item.source_path,
            "observation": item.observation,
            "locator": item.locator_json,
        }
        for item in ordered[:MAX_EVIDENCE_ITEMS]
    ]


def build_comparison_context(
    repository_a: Repository,
    repository_b: Repository,
    facts_a: Sequence[RepositoryFact],
    facts_b: Sequence[RepositoryFact],
    grounding_a: Sequence[Evidence],
    grounding_b: Sequence[Evidence],
) -> dict[str, Any]:
    """Build the bounded structured JSON context for one pair comparison.

    Args:
        repository_a / repository_b: the two repository rows (metadata
            only - see :func:`_repository_section`).
        facts_a / facts_b: one side's ``RepositoryFact`` rows (only the
            ``documentation`` category feeds the summary; ``value_json``
            is parsed - trusted server-written JSON).
        grounding_a / grounding_b: one side's citable grounding set (the
            R-83.4 ruling rows - documentation-category VALID Evidence;
            built by ``execution.purpose_grounding`` and passed unchanged
            so the context presents exactly the validated set).

    Returns:
        A dictionary with ``repository_a``, ``repository_b``,
        ``documentation_a``, ``documentation_b``, ``evidence`` (side A
        block then side B block) and ``limits`` blocks.

    Raises:
        (none - the grounding precondition is ``execution.py``'s explicit
        step before this builder is called; worker decision recorded in
        the P8-3 report.)
    """
    return {
        "repository_a": _repository_section(repository_a),
        "repository_b": _repository_section(repository_b),
        "documentation_a": _documentation_summary(facts_a),
        "documentation_b": _documentation_summary(facts_b),
        "evidence": _evidence_side_section(grounding_a, SIDE_A)
        + _evidence_side_section(grounding_b, SIDE_B),
        "limits": {"max_evidence_items": MAX_EVIDENCE_ITEMS},
    }


__all__ = ["build_comparison_context"]
