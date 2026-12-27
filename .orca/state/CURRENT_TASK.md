# Current Task

- **Task ID (runtime hint, machine-local):** P3-3.1 (Orca runtime 참조 — `.orca/local/run.md`)
- **Dispatch ID (runtime hint, machine-local):** Wave 2.5 단일 (마이크로 픽스)
- **Title:** P2-1 git runner UTF-8 디코딩 픽스 (P3-3 검증 중 실발견 버그)
- **Role:** implementer ×1 (infrastructure/git/runner.py + test_git_runner.py만)
- **Status:** IN_PROGRESS — Run 바인딩은 `.orca/local/run.md` 참조
- **Acceptance criteria:** `.orca/tmp/spec-p3-runner-utf8.md` — `encoding="utf-8"`+`errors="replace"` 최소 변경, runner 시맨틱 전체 보존, 비아스키 왕복+invalid 바이트 세이프티넷 테스트(수정 전 실패/후 통과 실측), 기존 383+4sk 유지, P3-3 우회(git_history.py) 무수정
- **Relevant context:** Wave 2 완료(P3-3 070a58a). P3-4는 이 픽스 settlement 후 디스패치(동기 흐름 create status="RUNNING" + FactCandidate 소비 계약 반영)
- **Report:** `.orca/state/reports/` — implementer 보고서 1건

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.