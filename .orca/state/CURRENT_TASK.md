# Current Task

- **Task ID (runtime hint, machine-local):** P2-1 + P2-2 (Orca runtime 참조 — `.orca/local/run.md`)
- **Dispatch ID (runtime hint, machine-local):** Wave 1 병렬 2건
- **Title:** Phase 2 Wave 1 — P2-1 Git CLI 인프라 + Workspace 경로 검증 (backend) 진행 중
- **Role:** implementer ×1 (P2-2 클론 UI는 settlement 완료 — 9536870)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** `.orca/tmp/spec-p2-git-infra.md` (runner·경로 검증·스크러빙·실 git 로컬 통합 테스트)
- **Relevant context:** PROJECT_CONTEXT §7.3 결정 2/3/4/7. Wave 2 P2-3(서비스+API)는 P2-1 settlement 후 스펙 작성
- **Report:** `.orca/state/reports/` — P2-2 보고서 커밋됨, P2-1 보고서 대기

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.