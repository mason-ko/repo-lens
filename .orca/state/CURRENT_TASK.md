# Current Task

- **Task ID (runtime hint, machine-local):** P2-4 (Orca runtime 참조 — `.orca/local/run.md`)
- **Dispatch ID (runtime hint, machine-local):** Wave 3 단일
- **Title:** Phase 2-4 문서화 (DEVELOPMENT.md §9 + README 항목 8 + 인용 출처 행)
- **Role:** implementer ×1 (문서 전담 — 인용 전용, 소스 무접촉)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** `.orca/tmp/spec-p2-docs.md` — §9 사실 전부 인용 대조, diff 순수 삽입, 오염 0건
- **Relevant context:** Wave 1·2 완료(P2-1 ebeebdd / P2-2 9536870 / P2-3 3b8e927). P1-5 33행 대조표 관행 미러
- **Report:** `.orca/state/reports/` — implementer 보고서 1건

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.