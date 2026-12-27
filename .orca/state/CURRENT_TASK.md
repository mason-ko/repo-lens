# Current Task

- **Task ID (runtime hint, machine-local):** Phase 3 prep (Orca runtime 참조 — `.orca/local/run.md` 갱신 필요)
- **Dispatch ID (runtime hint, machine-local):** NONE — Phase 3 Wave 1 스펙 작성 중
- **Title:** Phase 2 완료 체크포인트 → Phase 3 (Static Analysis Engine) 착수
- **Role:** coordinator
- **Status:** Phase 2 QA APPROVED — push+CI 관측 후 Phase 3 Run 생성·Wave 1 디스패치 예정
- **Acceptance criteria:** Phase 3 목표: 파일 트리 스캔, 통계, 언어 감지, 매니페스트/의존성/문서/테스트/CI 탐지, git 이력, 한도·제외 패턴 — 완료 조건: 실제 또는 Fixture 저장소 5개 분석, 원본 대조, UNKNOWN/ABSENT 구분
- **Relevant context:** PRODUCT 문서 읽기 필요(PRD 분석 FR, ARCHITECTURE §4/§5, DATA_MODEL RepositoryFact/AnalysisRun) — 언어 지원 범위 결정(§7.4) 포함. 사용자 대기: GITHUB_TOKEN(실레포 생태계 확인 + 실계정 검증)
- **Report:** `.orca/state/reports/` — P2 전 보고서 커밋됨

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.