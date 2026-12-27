# Current Task

- **Task ID (runtime hint, machine-local):** P6-7 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_adb358ae30cf
- **Title:** Phase 6-7: 문서화 (DEVELOPMENT.md §13 신규 + §12 정정 + schemas 예시)
- **Role:** implementer
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p6-7-docs.md`)
- **Acceptance criteria:** DEVELOPMENT.md §13 신규(9 H3) + §12 외과적 정정 3지점 + 인용 행 6건; 커맨드 계약 exit 0 (기준선 673+4 불변)
- **Relevant context:** P5-6 선례(§12 pure insertion 패턴), P6-2가 무효화한 서술(:805/:831/:1014-1015), schemas.py:39 예시 유효 id. 설계 문서 무수정, 과거 기록 보존, 수치 전부 실측
- **Report:** `.orca/state/reports/task_ddb564011e1c-implementer.md`(P6-6) + P6-7 보고서 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.