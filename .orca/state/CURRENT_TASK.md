# Current Task

- **Task ID (runtime hint, machine-local):** P6-5 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_5a8b3810bde3
- **Title:** Phase 6-5: 사용자 결정 서비스 (append-only 이력·분리 보장)
- **Role:** implementer
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p6-5-decision.md`)
- **Acceptance criteria:** services/decision_persistence.py(record_decision/get_current_decision/list_decision_history) + 테스트 ~9건(분리 보장 포함); 커맨드 계약 exit 0 (기준선 645+4)
- **Relevant context:** DATA_MODEL :126-137/:172-173/:183, PRD FR-06/FR-10, ARCHITECTURE §5 :193-195, 완료 조건 :171. recommendation/policy/P5-5 무수정 금지(분리)
- **Report:** `.orca/state/reports/task_3ee7a223d010-implementer.md`(P6-4) + P6-5 보고서 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.