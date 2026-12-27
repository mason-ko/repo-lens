# Current Task

- **Task ID (runtime hint, machine-local):** P6-3 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_f9b278852db8
- **Title:** Phase 6-3: 추천 분류 정책 (결정적 엔진 — 작업 1,2,3)
- **Role:** implementer
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p6-3-policy.md`)
- **Acceptance criteria:** `application/recommendation/policy.py` 순수 함수 derive_recommendation + RecommendationDraft; ruling 상수 고정(tier 80/60/40, gate 1/3·상충·LOW, confidence 신호 4종 합산 ±, DELETE unreachable); 테스트 매트릭스 12종; 커맨드 계약 exit 0 (기준선 611+4)
- **Relevant context:** ARCHITECTURE §5 :185/:188-192, PRD FR-06 :124-133/FR-07 :135-139, 완료 조건 :169/:170. ruling 상수 변경 금지(ask 필요). rule-5 재이연(R-P7 — affinity PRD 근거 부재, §7.7+오너 보고서 노출)
- **Report:** `.orca/state/reports/` — implementer 보고서 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.