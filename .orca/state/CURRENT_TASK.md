# Current Task

- **Task ID (runtime hint, machine-local):** P3-2 (Orca runtime 참조 — `.orca/local/run.md`)
- **Dispatch ID (runtime hint, machine-local):** Wave 1 잔여 1건
- **Title:** Phase 3 Wave 1 — P3-2 스캐너 코어 진행 중 (P3-1 settlement 완료 — b916bb1)
- **Role:** implementer ×1 (infrastructure/analyzers+filesystem + 테스트 3파일)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** `.orca/tmp/spec-p3-scanner.md` (트리 스캔·한도·언어 감지 순수 수집기, 네트워크 0·코드 실행 0)
- **Relevant context:** PROJECT_CONTEXT §7.4 결정 2/3/4. P3-1 산출물(domain/analysis, alembic head 2fa00e246106)은 무접촉. Wave 2 P3-3(탐지기+git 이력)은 settlement 후
- **Report:** `.orca/state/reports/` — P3-1 보고서 커밋됨, P3-2 보고서 대기

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.