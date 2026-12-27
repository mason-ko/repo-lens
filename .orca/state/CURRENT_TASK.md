# Current Task

- **Task ID (runtime hint, machine-local):** P3-1 + P3-2 (Orca runtime 참조 — `.orca/local/run.md`)
- **Dispatch ID (runtime hint, machine-local):** Wave 1 병렬 2건
- **Title:** Phase 3 Wave 1 — P3-1 Analysis 도메인+마이그레이션 ∥ P3-2 스캐너 코어
- **Role:** implementer ×2 (파일 트리 분리: domain/analysis+alembic+persistence ∥ infrastructure/analyzers+filesystem)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** `.orca/tmp/spec-p3-domain.md` (AnalysisRun/RepositoryFact 모델·마이그레이션·영속화 헬퍼, 기존 194 유지) + `.orca/tmp/spec-p3-scanner.md` (트리 스캔·한도·언어 감지 순수 수집기, 네트워크 0·코드 실행 0)
- **Relevant context:** PROJECT_CONTEXT §7.4 결정 2/3/4/6/7/8. Wave 2 P3-3(탐지기+git 이력)은 Wave 1 settlement 후
- **Report:** `.orca/state/reports/` — implementer 보고서 2건

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.