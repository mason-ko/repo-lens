# Current Task

- **Task ID (runtime hint, machine-local):** NONE
- **Dispatch ID (runtime hint, machine-local):** NONE
- **Title:** Phase 1 Wave 1 — P1-1 도메인 모델·migration·upsert / P1-2 GitHub 커넥터 / P1-4 저장소 목록 UI (병렬 ×3)
- **Role:** implementer ×3 (소유 범위 상충 없음 — 스펙 OWNERSHIP 참조)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** `.orca/tmp/spec-p1-{domain,github,frontend}.md` ACCEPTANCE CRITERIA (contract은 §7.2 + 스펙 고정 원문)
- **Relevant context:** PROJECT_CONTEXT §7.2 (Phase 1 통합 결정 8건), GITHUB_TOKEN 공백 — 실계정 검증은 사용자 설정 후 별도 (fixture 전략)
- **Report:** `.orca/state/reports/` — Wave 1 보고서 3건 (`<task-id>-implementer.md`)

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.