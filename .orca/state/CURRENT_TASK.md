# Current Task

- **Task ID (runtime hint, machine-local):** P5-6 ( upcoming — 스펙 작성 중)
- **Dispatch ID (runtime hint, machine-local):** TBD
- **Title:** Phase 5-6: DEVELOPMENT.md §12 문서화 (LLM Adapter 및 Evaluation)
- **Role:** implementer (docs)
- **Status:** SPEC_WRITING — P5-5 완료 (0f39285), Phase 5 구현 작업 전부 settlement, 문서화 판정(P4-5 §11 선례)
- **Acceptance criteria:** §12 pure insertion(기존 섹션 무수정), 인용 대조표 행 추가, 사실 기준 준수(모든 수치·명령은 보고서/결정 기록 인용), 오염 scan 0건
- **Relevant context:** P5-1~P5-5 완료 (593+4 기준선). DEVELOPMENT.md §8-§11 phase 섹션 선례, §인용 출처 표, P4-5 보고서(c8aed06) 선례
- **Report:** `.orca/state/reports/` — implementer 보고서 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.