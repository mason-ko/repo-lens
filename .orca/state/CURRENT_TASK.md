# Current Task

- **Task ID (runtime hint, machine-local):** P6-3 (settled) → P6-4 (prep)
- **Dispatch ID (runtime hint, machine-local):** 없음 (ctx_f9b278852db8 릴리스 완료)
- **Title:** Phase 6-3 완료·검증 — P6-4 추천 저장/오케스트레이션 스펙 작성 중
- **Role:** Coordinator
- **Status:** P6-3 SETTLED (1994f7e) — pytest 633+4 독립 검증, ruling 상수 9종 대조, 오염 0, worker decision 8건 수락. 다음: P6-4 스펙(저장/오케스트레이션 ruling) → 디스패치
- **Acceptance criteria:** P6-4 — recommendation_persistence + recommendation_orchestration + 테스트; 커맨드 계약 exit 0 (기준선 633+4)
- **Relevant context:** P5-5 선례(list_evaluations :117, reason codes :75-76, rollback :199-201), P6-1 UNIQUE 약속(중복 시 명확 오류), 완료 조건 :169. §7.7 기록 대상: R-P3 상수·FR-07 출처 품질·rule-5 2차 이연
- **Report:** `.orca/state/reports/task_5c5ad95e5e81-implementer.md` — 본 state 커밋에 포함

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.