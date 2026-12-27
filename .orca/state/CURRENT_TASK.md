# Current Task

- **Task ID (runtime hint, machine-local):** NONE
- **Dispatch ID (runtime hint, machine-local):** NONE
- **Title:** Phase 1 Wave 2 — P1-3 저장소 조회 API·동기화 오케스트레이션 (진행 중)
- **Role:** implementer (단일 활성 워커)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** `.orca/tmp/spec-p1-api.md` (고정 계약 + Coordinator 추가 결정 2건: 실 DB upgrade 전제, ValidationError→502)
- **Relevant context:** P1-1/P1-2/P1-4 settlement 완료 — 모델·업서트·커넥터·프론트 계약 소비 가능, 실 DB는 baseline `fdd62b51799c` (P1-3이 smoke 전 upgrade), GITHUB_TOKEN 공백 (fixture/fake 전략)
- **Report:** `.orca/state/reports/` — P1-3 보고서 대기 (P1-1/P1-2/P1-4 커밋 완료)

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.