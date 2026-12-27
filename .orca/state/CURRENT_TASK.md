# Current Task

- **Task ID (runtime hint, machine-local):** P5-2 ( upcoming — spec 작성 중)
- **Dispatch ID (runtime hint, machine-local):** TBD
- **Title:** Phase 5-2: Context Builder + Prompt Version 관리
- **Role:** implementer
- **Status:** SPEC_WRITING — P5-1 완료 (2f2b6c7), P5-2 스펙 작성 중
- **Acceptance criteria:** EVALUATION_CONTEXT 상수 + 빌더 함수, 프롬프트 템플릿 + 버전 상수, 단위 테스트
- **Relevant context:** P5-1 완료 (509+4 기준선). DEVELOPMENT_PLAN :132-133 (Phase 5 작업 4-5). P5-1 LLM Adapter 인프라 활용
- **Report:** `.orca/state/reports/` — implementer 보고서 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.