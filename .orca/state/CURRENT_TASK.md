# Current Task

- **Task ID (runtime hint, machine-local):** P8-1 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_9a1b814bc81f
- **Title:** Phase 8-1: RepositoryRelation 도메인 모델 + 마이그레이션 (comparison 도메인 토대)
- **Role:** implementer (backend 도메인 wave — application/api/frontend 무접촉)
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p8-1-relation-domain.md`)
- **Acceptance criteria:** RepositoryRelation 모델 DATA_MODEL :139-152 필드별 대응 + RELATION_TYPES 4값 verbatim 독립 상수 + validate -> str quoting; UNIQUE `uq_repository_relations_pair_type_key` + Index source; similarity_score nullable Integer(NULL=미판정)/explanation Text NOT NULL/bare FK×2 no-cascade/relationship() 0/CHECK 0; 마이그레이션 down_revision `f24cf6cbae63` 단일 head + round trip 독립 2회; tests/test_comparison_models.py green — baseline 731+4+신규 정밀 일치; backend 커맨드 계약 4종 exit 0 + frontend 무접촉 diff 증명; DATA_MODEL/application/api 무수정; 오염 스캔 0 hit + 양성 대조; ruling 6건+관측 기록(오너 검토 요청 등급)
- **Relevant context:** P6-1 템플릿(domain/recommendation/models.py — docstring 대응표/독립 상수/네이밍 선례), Phase 8 wave 계획 8건은 STATE.md Active work, ruling 선기록 6건(쌍 정규화 앱 계층/프리체크 silent overwrite 금지/저장소 수준 관측 R-Y8.3 등급/자기 쌍 가드+언어 전용 금지 P8-2/P8-4 이관/index 최소 선택), 오염 스캔 규율(python codepoint 스캔 + 양성 대조 chr() 픽스처 — literal range 패턴은 Cyrillic/Vietnamese 범위 함정 주의), Phase 7 체크포인트 완료(a090828 + CI green)
- **Report:** `.orca/state/reports/task_3a49fccb3c3e-implementer.md` 예정 (ruling 반영 기록 + round trip 근거 2회 + 카운트 정밀 + 오염/양성 대조 증명 필수)

The Coordinator updates this file when a task becomes active and clears it when the task is
complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.