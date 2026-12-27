# Current Task

- **Task ID (runtime hint, machine-local):** P7-1 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_78a0825e26ca
- **Title:** Phase 7-1: API analysis 읽기 도메인 (repository detail/runs/facts)
- **Role:** implementer
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p7-1-api-analysis.md`)
- **Acceptance criteria:** routes/analysis.py 엔드포인트 4종(opaque 404·contract docstring·availability passthrough) + 테스트 7종; 커맨드 계약 exit 0 (기준선 673+4)
- **Relevant context:** 기존 라우터 관행(SessionDep/opaque 404 fixed message/contract-pinned docstring), analysis_runs/repository_facts 테이블 shape, Wave 계획 STATE Active work 참조 (P7-2 evaluation/spec → P7-3 decision/트리거 → P7-4 셸)
- **Report:** `.orca/state/reports/task_1e076e99798b-implementer.md` 예정 (contract docstring 전문 = P7-4 이관용)

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.