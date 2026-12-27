# Current Task

- **Task ID (runtime hint, machine-local):** P4-6 (Orca runtime 참조 — `.orca/local/run.md`)
- **Dispatch ID (runtime hint, machine-local):** 미디스패치
- **Title:** Phase 4-6: QA gate — 전 스택 검증 + 안전 감사 + Evidence 규율 확인
- **Role:** qa
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조 (Phase 4 Run)
- **Acceptance criteria:** 전 스택 커맨드 계약 8종 exit 0(backend 4 + frontend 4) + 안전 감사(shell=True 0·토큰 로깅 0·읽기 전용 git·네트워크 0·GitHub 쓰기 0·시크릿 0) + Evidence 규율 검증(실패→ABSENT 0·coverage/run 격리/거부 재확인) + Phase 4 완료 조건 :124-127 전부 충족 + 오염 0건
- **Relevant context:** Phase 4-1~4-5 완료(489+4 기준선, §11 문서화 완료). QA는 P3-6 선례 미러(409+4/76/76 → 489+4/76/76 기대)
- **Report:** `.orca/state/reports/` — qa 보고서 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.