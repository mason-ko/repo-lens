"""Evaluation profile: the default criterion vocabulary (Phase 6-2).

Source of truth: PRD FR-05 평가 영역 — the ten-item evaluation-area list
under ``### FR-05 AI 평가`` in ``docs/PRD.md`` (:103-112; the P6-2 spec
references :104-114, an off-by-one against the current document). This
module pins that list as the product's evaluation vocabulary — the single
canonical source for both the stable identifiers (``criterion_id``,
English snake_case: what the database, the server-side validation and the
prompt templates use) and the PRD-original Korean labels (``label``,
exact spelling, never re-translated: what the LLM sees in the context).
ARCHITECTURE.md section 6 rule-2 ("허용된 평가 항목인지", :220) verifies
against this vocabulary; the rule-2 check lives in
``app.application.evaluation.validation`` (P6-2 fulfills the R2 follow-up).

"프로필 기본값" (profile default) meaning: a single ``DEFAULT_PROFILE``
is the whole configuration surface — no config file, no ``Settings`` key,
no profile multiplexing. The MVP is a single-user local app and no
demonstrated need for selectable profiles exists (AGENTS.md — do not add
infrastructure without a demonstrated need). A future task may add profile
selection only when that need is demonstrated.

Position rationale: domain vocabulary constants live in the domain layer
(the ``FACT_CATEGORIES``-in-``domain/analysis`` convention — P3-1; the
``RECOMMENDED_CATEGORIES``-in-``domain/recommendation`` convention —
P6-1). ``profile.py`` sits beside ``domain/evaluation/models.py`` for the
same reason; it carries no SQLAlchemy model (the ``Evaluation.criterion``
column is already a generous ``String(64)`` — vocabulary enforcement is
app-layer, DATA_MODEL is not modified).

Scope note (Coordinator ruling — minimal choice): the criterion ↔ fact
category *affinity* mapping is deliberately NOT defined here; it is a
P6-3 (rule-5 relevance) design decision. No mapping without a PRD basis
is invented (AGENTS.md — never invent facts/requirements).
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CriterionSpec:
    """One evaluation criterion: stable id + PRD-original label.

    Attributes:
        criterion_id: the stable English snake_case identifier (DB /
            validation / prompt vocabulary).
        label: the PRD FR-05 Korean label, verbatim spelling (LLM
            context exposure only — never an identifier).
    """

    criterion_id: str
    label: str


@dataclass(frozen=True, slots=True)
class EvaluationProfile:
    """A named evaluation criterion vocabulary.

    Attributes:
        name: the profile identifier (``"default"`` for ``DEFAULT_PROFILE``).
        criteria: the criterion specs in profile order (``DEFAULT_PROFILE``
            follows the PRD FR-05 list order 1-10).
    """

    name: str
    criteria: tuple[CriterionSpec, ...]


# PRD FR-05 평가 영역 1-10 (docs/PRD.md :103-112) — exact spelling, in PRD
# order. The frozen dataclass shape mirrors the pinned-vocabulary precedent
# (``ManifestDefinition`` in the analyzers).
DEFAULT_PROFILE: EvaluationProfile = EvaluationProfile(
    name="default",
    criteria=(
        CriterionSpec("purpose_clarity", "프로젝트 목적의 명확성"),
        CriterionSpec("implementation_completeness", "구현 완성도"),
        CriterionSpec("technical_depth", "기술적 깊이"),
        CriterionSpec("architecture_structure", "아키텍처 및 코드 구조"),
        CriterionSpec("documentation", "문서화 수준"),
        CriterionSpec("testing_verification", "테스트 및 검증 수준"),
        CriterionSpec("originality_differentiation", "독창성 및 차별성"),
        CriterionSpec("reusability", "재활용 가능성"),
        CriterionSpec("portfolio_value", "포트폴리오 가치"),
        CriterionSpec("maintenance_necessity", "유지 필요성"),
    ),
)

# The stable criterion identifiers (rule-2 vocabulary). Derived from
# ``DEFAULT_PROFILE`` so the two can never drift.
PROFILE_CRITERION_IDS: frozenset[str] = frozenset(
    spec.criterion_id for spec in DEFAULT_PROFILE.criteria
)


def validate_criterion_id(value: str) -> str:
    """Fast-fail on a value outside ``PROFILE_CRITERION_IDS`` (ValueError).

    Returns the validated value (P6-1 ``validate_recommended_category``
    pattern mirror — ``-> str`` signature per P6-1 worker decision 1).
    Strict exact match: no strip, no case folding, no label matching
    (the rule-2 server check in ``validation.py`` strips surrounding
    whitespace before matching — the layers have different tolerances by
    design; recorded in the P6-2 report).
    """
    if value not in PROFILE_CRITERION_IDS:
        raise ValueError(
            f"unknown criterion id {value!r}; expected one of "
            f"{sorted(PROFILE_CRITERION_IDS)}"
        )
    return value
