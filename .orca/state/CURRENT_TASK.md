# Current Task

- **Task ID (runtime hint, machine-local):** P5-7 ( upcoming — 디스패치 직전)
- **Dispatch ID (runtime hint, machine-local):** TBD
- **Title:** Phase 5-7: QA 게이트 — 전 스택 검증 + 안전 감사 + 평가 규율 확인
- **Role:** QA
- **Status:** SPEC_WRITING — P5-6 완료 (b6572ec), QA 스펙 작성 완료 (`.orca/tmp/spec-p5-7-qa.md`), 디스패치 직전
- **Acceptance criteria:** 커맨드 계약 8건 exit 0(backend 593+4 / frontend 76 기대), 안전 감사 위반 0, 평가/Evidence 규율 위반 0, 완료 조건 :147-152 검증 경로 확인(:147/:151 오너 대기 정직성), §12 사실 스팟체크, 오염 0건, verdict 판정
- **Relevant context:** P5-1~P5-6 완료 (593+4 기준선). P3-6(task_7cd339250e5c)/P4-6(e3a903c) QA 선례 미러. 체크포인트는 QA 통과 후
- **Report:** `.orca/state/reports/` — qa 보고서 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.