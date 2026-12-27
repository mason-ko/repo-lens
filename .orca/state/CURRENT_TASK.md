# Current Task

- **Task ID (runtime hint, machine-local):** P7-5 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_7d41e0c36974
- **Title:** Phase 7-5: Dashboard + Explorer 내비 + Repository Detail 화면
- **Role:** implementer
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p7-5-screens.md`)
- **Acceptance criteria:** frontend 커맨드 계약 4종 exit 0 (baseline 102 + 신규 ~20-28건); Dashboard 정직 버전(aggregate 엔드포인트 발명 금지); Detail runs DESC/facts ASC passthrough + availability 배지 규율(§7.4); 재평가 트리거 409 verbatim+Settings 가이던스/FAILED 200 성공 경로; backend 무접촉(731+4 불변)
- **Relevant context:** StateViews/클라이언트 5종/fixtures builder 재사용 (P7-4 기반), Page/View/Helpers 분리 + options factory + renderToStaticMarkup 관행, Explorer 기존 테스트 최소 갱신 허용(행 기록), placeholder 2종만 교체
- **Report:** `.orca/state/reports/task_63e60bcf790a-implementer.md` 예정 (availability 규율 증명 + 409/502 verbatim 표시 증명 필수)

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.