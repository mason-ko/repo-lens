# Current Task

- **Task ID (runtime hint, machine-local):** P7-7 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_b4bcd2a61a4b
- **Title:** Phase 7-7: Decision History + 최종 분류 변경 + 명세서 복사 (Flow D)
- **Role:** implementer
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p7-7-decision-flowd.md`)
- **Acceptance criteria:** frontend 커맨드 계약 4종 exit 0 (baseline 197 + 신규 ~20-30건); Decision History 화면 (current 정직 null/history ASC/폼 select 6종 직접 결정 라벨/422 verbatim/append-only UI 금지 pin); Flow D 명세서 UI (markdown pre 원문 — 렌더러 금지/복사 fallback/409 verbatim/결정 이력 링크); backend 무접촉 (731+4 불변)
- **Relevant context:** Flow A :43 (근거 확인→결정 연속 액션), Flow D :57-61 (복사 전달 — 코드 수정 없음), FR-10 :162-166 (AI 추천/사용자 결정 분리), FR-11 6절 (백엔드 생성기 고정), recommendation_id 연결은 residual decision (run fan-out N+1 발명 금지 ruling)
- **Report:** `.orca/state/reports/task_365c6ca5112c-implementer.md` 예정 (append-only 증명 + 422/409 verbatim 증명 + residual 기록 필수)

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.