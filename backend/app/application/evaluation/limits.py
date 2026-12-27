"""Evaluation-context size limits (Phase 5-2).

ARCHITECTURE.md section 6 requires the LLM input to be a *bounded-size*
structured Context. The token budget is managed through these item caps
rather than a token counter: the evidence list is capped at
``MAX_EVIDENCE_ITEMS`` and the per-category fact representation is capped at
``MAX_FACTS_PER_CATEGORY``.

The design-contract sketch also showed a ``limits.max_context_tokens`` key;
no ``MAX_CONTEXT_TOKENS`` constant or token-counting enforcement is defined
for this task (the Coordinator's Option A ruling: the budget is the item
caps), so the context's ``limits`` block reports the two caps that actually
apply instead of a token figure that nothing enforces.
"""

from typing import Final

# Maximum number of Evidence rows included in the evaluation Context.
# Evidence is sorted by ``id`` ascending and only the top this-many are kept
# (design contract section 2).
MAX_EVIDENCE_ITEMS: Final = 50

# Maximum number of per-category fact entries represented individually in
# ``facts_summary``. The ``structure.languages`` mapping (one entry per
# detected language — the only summary structure that grows with
# repository-specific items) is capped at this count; languages beyond the
# cap are represented by ``structure.languages_extra_count``. Every other
# summary field aggregates over a fixed fact-key vocabulary and is inherently
# bounded, so the cap does not alter them (worker decision, recorded in the
# P5-2 report).
MAX_FACTS_PER_CATEGORY: Final = 10

__all__ = ["MAX_EVIDENCE_ITEMS", "MAX_FACTS_PER_CATEGORY"]
