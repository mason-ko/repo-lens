# Current Task

- **Task ID (runtime hint, machine-local):** P4-5 (Orca runtime 참조 — `.orca/local/run.md`)
- **Dispatch ID (runtime hint, machine-local):** 미디스패치
- **Title:** Phase 4-5: 문서 (DEVELOPMENT.md §11 "Evidence Engine")
- **Role:** implementer
- **Status:** PLANNED — Run 바인딩은 `.orca/local/run.md` 참조 (Phase 4 Run)
- **Acceptance criteria:** DEVELOPMENT.md에 §11 "Evidence Engine (Phase 4)" 추가(P3-5 §10 선례 미러) + 인용 대조표 갱신(P4 task ID + commit hash) + H2 11→12
- **Relevant context:** Phase 4 완료 조건 4건(:124-127) 모두 통합 검증 완료(37112c0 — 489+4 기준선). P4-1~P4-4 산출물 요약: Evidence 모델 12필드+마이그레이션+영속화 헬퍼(P4-1) / issuer 5 source_type 발급+coverage grounding+content_hash sha256(P4-2) / lookup+validate API(P4-3) / 완료 조건 검증+GIT_HISTORY locator 조정(P4-4)
- **Report:** `.orca/state/reports/` — implementer 보고서 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.