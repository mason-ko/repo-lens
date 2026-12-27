# Current Task

- **Task ID (runtime hint, machine-local):** P6-6 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_3088009674af
- **Title:** Phase 6-6: 개선 명세서 Markdown 생성 (FR-11 6개 절·IMPROVE 전용·결정론)
- **Role:** implementer
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p6-6-specmd.md`)
- **Acceptance criteria:** application/recommendation/spec_markdown.py(순수 생성 함수 + __init__ export) + 테스트 ~11건; 커맨드 계약 exit 0 (기준선 656+4)
- **Relevant context:** PRD FR-11 :168-175(6개 절), Flow D :57-62(사용자 복사·외부 Agent·자체 코드 수정 없음), 성공 기준 :198 item 9. 파일 쓰기/DB/LLM 접근 없음, reasoning 인용 금지, 기존 파일 무수정(module+__init__+테스트로 한정)
- **Report:** `.orca/state/reports/task_191a66484fe1-implementer.md`(P6-5) + P6-6 보고서 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.