# Current Task

- **Task ID (runtime hint, machine-local):** P2-3 (Orca runtime 참조 — `.orca/local/run.md`)
- **Dispatch ID (runtime hint, machine-local):** Wave 2 단일
- **Title:** Phase 2-3 클론 서비스 + API (POST /repositories/clone)
- **Role:** implementer ×1 (backend — P2-1 인프라 소비, P2-2 pinned 계약 미러)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** `.orca/tmp/spec-p2-clone-api.md` — pinned 계약 + §7.3 결정 3/5/6/7/8 + 오류 분류 whitelist + 실 git 로컬 통합 + 기존 143건 유지
- **Relevant context:** Wave 1 완료(P2-1 ebeebdd / P2-2 9536870). infrastructure/git 무접촉(소비만), 신규 엔티티 금지(§7.3 결정 1), 100-id 상한 422 강제
- **Report:** `.orca/state/reports/` — implementer 보고서 1건

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.