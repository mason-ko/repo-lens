# Current Task

- **Task ID (runtime hint, machine-local):** NONE
- **Dispatch ID (runtime hint, machine-local):** NONE
- **Title:** Phase 1 완료 — Phase 2 착수 준비
- **Role:** coordinator
- **Status:** Phase 1 QA APPROVED, push+CI 관측 중 → Phase 2 Run 생성 예정
- **Acceptance criteria:** Phase 2 목표: 로컬 저장소 매니저 (workspace 경로 설정, clone 대상 선택, 기존 clone 확인, clone/fetch-update, 진행 상태·오류 저장, 경로 검증, Git 명령 인자 안전, 재시도)
- **Relevant context:** Phase 1 완료 (M2) — 저장소 목록 수집·조회·선택 UI. Phase 2는 로컬 clone 관리 + workspace 경로 안전 검증
- **Report:** Phase 1 QA 보고서 `.orca/state/reports/task_c56269156c76-qa.md` (APPROVED)

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.