# Project State

> Compact recovery snapshot of project-wide facts. Orca runtime records remain
> authoritative for live Run/Task/Dispatch status. Update after meaningful transitions.

- **Project:** RepoLens — Phase 5 구현 (LLM Adapter 및 Evaluation)
- **Objective:** Phase 5: OpenAI-compatible Adapter, Context Builder, Prompt Version, Pydantic 스키마 + Evidence ID 검증, 항목별 실행·보류 처리, 결과 저장 및 재평가
- **Current milestone:** M5 진행 중 — Phase 0-4 완료·검증, Phase 5 구현 작업 완료(P5-1~P5-5 전부 settlement), QA 게이트 + 체크포인트 남음
- **Overall status:** IN_PROGRESS
- **Last updated:** 2026-12-27

> Machine-local runtime information — including the Orca Run ID bound to this machine —
> lives in `.orca/local/run.md` (gitignored), not here. Never commit Run/Task/Dispatch
> runtime IDs to shared state files.

## Active work
- **Phase 5-5 complete** — 결과 저장 및 재평가 (0f39285): Evaluation 도메인 모델(DATA_MODEL :87-101 항목별 1행, R3 missing_information_json/R4 grade 편차 docstring 기록) + save_evaluation_result/list_evaluations + reevaluate_repository(run_analysis+execute_evaluation 조립, append-only 새 AnalysisRun, prompt_version/model_identifier 기록) + 마이그레이션 023842aaa24a(round trip+check 실측), 19 tests(593+4 full suite, baseline 574+4 preserved)
- **Phase 5 다음**: 완료 경로 — (1) DEVELOPMENT.md §12 "Evaluation (Phase 5)" 문서화 판정(P4-5 §11 선례) (2) QA 게이트(P4-6/P3-6 패턴) (3) 체크포인트: PROJECT_CONTEXT §7.6 Phase 5 결정 기록(R1-R5 + 워커 ruling들) + §1 갱신 + push(미푸시: 2f2b6c7 이후 전량) + 오너 보고서
- DATA_MODEL gap 플래그(오너 검토, 비차단): Evidence에 fact_key 컬럼 없음 → category 수준 조인(§7.5 결정 3) — fact_key 수준 정밀도는 스키마 추가 필요, Phase 4 체크포인트에서 오너 검토 요청함

## Blockers / decisions
- 하드 블로커 없음 — **사용자 대기(비차단)**: `.env` `GITHUB_TOKEN` 설정 시 (1) Phase 1 실계정 sync (2) Phase 2 실계정 clone+update 멱등 (3) "실제 보유 레포 생태계 확인"에 따른 Phase 3 언어 지원 범위 확정 (§7.4 결정 2 baseline: Python+JS/TS 우선, 타 생태계는 매니페스트 존재 탐지만 → 의존성 UNKNOWN)
- §7.4 결정 10건 기록(64a9d3b): API 엔드포인트 없음(Phase 7 이월), availability 규율(ABSENT=확실한 부재 / UNKNOWN=수집 실패·한도·미지원 / 실패를 부재로 취급 금지), 한도 상수(1MiB/10,000파일/제외 디렉토리/symlink 미추적), git 이력은 P2-1 runner 읽기 전용, 동기 실행+§8 status 부분집합, category 9종
- 제품 오너 전달 대기 항목: §7.3 DATA_MODEL gap(clone-job/error 엔티티), Phase 3 언어 범위 재확신 시점
- Phase 5 체크포인트 이월 판정: (1) `model_identifier` 빈 문자열 경계(llm_model 미설정 시 "" 기록 가능) — P5-5 계약 문자 그대로의 결과, Phase 7 트리거의 설정 검증으로 수렴 ruling (2) PROJECT_CONTEXT §7.6 미기록 — R1(extra="forbid" 보류)/R2(rule-2/5 후속 예약)/R3(missing_information_json)/R4(grade NULL) + P5-1~P5-4 ruling들을 체크포인트에서 일괄 기록 (3) "최소 5개 서로 다른 성격의 레포 평가" 완료 조건 — 로컬 LLM 엔드포인트 필요, 오너 대기(GITHUB_TOKEN과 동일 등급)
- P3-1 settlement에서 계승할 계약 노트: (1) P3-4는 동기 흐름에서 run을 `status="RUNNING"`으로 생성해야 함(finish는 RUNNING 소스만 허용) (2) commit_sha 형식(40 hex) 검증은 P3-3 git 이력 수집기 책임 (3) 프로덕션 FK PRAGMA 공백(SQLite 기본 off, build_engine 무접촉) — Phase 4 후보 이월, 테스트는 엔진별 PRAGMA ON
- P3-1 편차 2건 수락: alembic/env.py registration import 1줄(P1-1 선례, alembic check 정합 증명) / utc_now_naive cross-domain import(단일 시계 정의 보존) — worker 결정 11건 전부 수락, commit_sha nullable ruling 반영(결정 11, f4e8a9d)
- 이월 유지: httpx2, script.py.mako, 동시성 잠금, jsdom/testing-library, 기동 로그 port 필드, stderr whitelist 오탐 가능

## Next action
- Phase 5 완료 경로 착수: (1) DEVELOPMENT.md §12 문서화 판정(P4-5 선례 — §11 Evidence Engine 추가됨) (2) QA 게이트 디스패치(전 스택 커맨드 계약 + 안전 감사 + Evidence/평가 규율 + 완료 조건 :143-149 검증) (3) 체크포인트 — PROJECT_CONTEXT §7.6 기록(R1-R5+워커 ruling 일괄) + §1 갱신 + push(2f2b6c7..현재 전량 미푸시) + 오너 보고서(5-repo 완료 조건 로컬 LLM 필요 + DATA_MODEL fact_key gap + GITHUB_METADATA ruling)
- P3-4 PROJECT_CONTEXT 기록 요청 판단: **기록 불요** — status 매핑 해석(truncated=한도 트리거)은 스펙 판정 기준("수집 오류/한도/실패 유무") 내 해석이고, local_path 경로 소 해석은 구현 세부(보고서+모듈 docstring 기록). local_path vs full_name divergence는 STATE 계승 노트로 유지(Phase 7 API 연결 시 재검토)
- P3-3 PROJECT_CONTEXT 기록 요청 판단: **기록 불요** — source_type 매핑/존재-only 생태계 어휘는 모듈 상수+테스트로 고정된 구현 어휘이고 §7.4 결정 2가 baseline/존재-only 분할을 이미 규정

## Recent completed work
- 2026-12-27: **Phase 5-5 settlement** (0f39285) — 결과 저장 및 재평가: Evaluation 도메인 모델(DATA_MODEL :87-101 대응, R3/R4 편차 docstring) + save_evaluation_result/list_evaluations(호출당 1 커밋) + reevaluate_repository(run_analysis/execute_evaluation 조립, FAILED·빈 evidence 생략, EvaluationExecutionError 무포장 전파) + 마이그레이션 023842aaa24a(Coordinator 독립 round trip+check 재검증), 19 tests(593+4 full suite 독립 재실행 일치, baseline 574+4 preserved), worker 결정 9건 전부 수락(R3 nullable 해석, (created_at,id)/(category,fact_key) 결정론적 정렬, rollback 후 ReevaluationError, repository 가드 없음, run 재부착, criterion String(64), env.py 주석 갱신, caplog 전제 실측), 오염 0건(소스 7파일+보고서 스캔 클린). **Ruling**: model_identifier "" 경계는 계약 문자 그대로 수용 → Phase 7 트리거 설정 검증으로 수렴(체크포인트 기록)
- 2026-12-27: **Phase 5-4 settlement** (e875439) — 평가 항목별 실행 오케스트레이션(execute_evaluation 6단계: context→messages→LLM→schema→validation→prompt_version 기록) + 판단 보류 처리(has_deferred_judgement/get_limitations_summary/get_missing_information_summary) + EvaluationExecutionError 래핑, 15 tests(574+4 full suite, baseline 559+4 preserved), worker 결정 10건 수락(__init__.py export, ValidationError catch, dead import 제거, sorted(set) 결정론적 순서, evaluation 변수명, ChatCompletionResponse import 경로, 예외 tuple 명시, prompt_version 성공 시만 기록, MagicMock spec, 예외 메시지 contract 그대로), 오염 0건. **Scope flags**: rule-2/rule-5 validation 이월, model_identifier 기록 이월
- 2026-12-27: **Phase 5-3 settlement** (930b244) — Pydantic 출력 스키마(EvaluationCriterion/EvaluationResult) + Evidence ID 참조 검증(존재/Repository/AnalysisRun 격리), str↔UUID normalization(worker decision 2, context.py:161 근거), 28 tests(559+4 full suite, baseline 531+4 preserved), worker 결정 6건 수락(__init__.py export 추가, str↔UUID normalization, English docstrings, extra fields ignored, in-memory fixtures, ruff auto-fixes), 오염 0건
- 2026-12-27: **Phase 5-2 settlement** (b90f74e) — Context Builder + Prompt Version 관리(build_evaluation_context 5개 블록 + PROMPT_VERSION="eval-v1" + MAX_EVIDENCE_ITEMS=50/MAX_FACTS_PER_CATEGORY=10), 22 tests(531+4 full suite, baseline 509+4 preserved), Option A ruling 적용(미수집 필드 5건 제외: repository language/stars/forks/open_issues, test_frameworks, has_docs/doc_files, first_commit/contributors), worker 결정 15건 수락(5건 Option A 제외 + 10건 design choices within Option A), 오염 0건
- 2026-12-27: **Phase 5-1 settlement** (2f2b6c7) — LLM Adapter 인프라(OpenAIClient httpx + 예외 계층 LLMAdapterError/TimeoutError/ParseError + 200-char masked snippets + dataclasses ChatMessage/ChatCompletionResponse), 20 tests(509+4 full suite, baseline 489+4 preserved), 보안 규율 준수(API key never logged, snippet masking), worker 결정 7건 수락(config.py 무수정 — 기존 Phase 0-3 설정 보존, API key private, http_client injection, max_tokens None omit, ValueError catch, model fallback, doc-reference discrepancies flag), 오염 0건
- 2026-12-27: **Phase 4 complete** — QA APPROVED (e3a903c, blocking 0건): 전 스택 489+4/76/76 정확 일치, 안전 감사 위반 0(shell=True 0·토큰 로깅 0·읽기 전용 git만·네트워크 0·GitHub 쓰기 0·시크릿 0), Evidence 규율 위반 0(실패→ABSENT 0·status 매핑·first-wins·40-hex·locator 관행), 완료 조건 :124-127 4건 전부 충족, 오염 0건(문서 228행+보고서 5건+소스 16건), 크로스-phase 일관성 0 위반. **Phase 4 산출물**: Evidence 모델 12필드+마이그레이션(ad7dcf45b38f)+영속화 헬퍼(P4-1) / issuer 5 source_type 발급+coverage grounding+content_hash sha256(P4-2) / lookup+validate API(P4-3) / 완료 조건 검증+GIT_HISTORY locator 조정(P4-4) / DEVELOPMENT.md §11 문서화(P4-5)
- 2026-12-27: Phase 4-5 settlement (c8aed06) — DEVELOPMENT.md §11 "Evidence Engine (Phase 4)" 추가(+228/-0 pure insertion, H3 4종 + 인용 대조표 4행 22→26), H2 11→12, 오염 scan 0건, 전 수치 실측(상수 행번호/commit hash/테스트 80건/전역 489+4), worker 결정 9건 전부 수락
- 2026-12-27: Phase 4-4 settlement (37112c0) — GIT_HISTORY locator 조정(issuer `locator_json={"commit_sha": <40-hex>}` 기록, P4-3 validator 관례 정합) + 완료 조건 검증 통합 테스트 7건(coverage/run 격리/거부/integration flow/locator), 전역 489 passed+4 skipped 독립 재실행 일치, 오염 0건(소스 3파일+보고서 1건 스캔 클린), worker 결정 9건 전부 수락. **Phase 4 완료 조건 4건(:124-127) 모두 통합 검증 완료**
- 2026-12-27: Phase 4 Wave 2 settlement (cb21592) — P4-2 issuer(712줄, 18 tests: 5 source_type 매핑+coverage grounding+content_hash sha256+excerpt 2KiB+locator 파생+cap 500+FAILED 0건+오케스트레이션 통합) + P4-3 API(lookup+validate, 33 tests: 조회 404/422/limit 검증+validate lifecycle FILE/MANIFEST 해시 비교·GIT_HISTORY cat-file 재검사·GITHUB_METADATA/STATIC_ANALYSIS 상태 유지), 전역 482 passed+4 skipped 독립 재실행 일치, 오염 0건(소스 8파일+보고서 2건 스캔 클린), worker 결정 27건(13+14) 전부 수락. **조정 지점**: GIT_HISTORY sha locator 관례(P4-3는 `locator_json["commit_sha"]` 읽기, P4-2는 observation 텍스트만 — P4-4에서 issuer 조정 필요)
- 2026-12-27: P3-6 QA settlement (936b139) — **verdict APPROVED, blocking 0**: 전 스택 커맨드 계약 8종 exit 0(409+4/76/76 기대값 정확 일치, skip=1314 관례 -rs 실측), 안전 감사(shell=True 실사용 0·토큰 로깅 0·읽기 전용 git 명령 5종·네트워크 0·GitHub 쓰기 0·시크릿 0), Evidence 규율 위반 0(실패→ABSENT 0·status 매핑·first-wins·40-hex 방어 재검사), 크로스-phase 일관성 0 위반(RUNNING 계약·ScanResult shape·alembic 체인·runner append-only +80/−0), 문서 수치 조작 0·오염 0, 완료 조건 :102-106 전부 충족. Coordinator 독립 spot 재실행 409+4 일치. non-blocking 4건 adjudicated(상단 Active work 참조)
- 2026-12-27: P3-5 settlement (ef8b74e) — DEVELOPMENT.md §10 "정적 분석 엔진 (Phase 3)" pure insertion(+154/-0, 삭제 0행) + 인용 대조표 17→22행(P3 5행: task ID+커밋 해시), H2 10→11, 수치 전수 대조(상수 6건 코드 행번호 포함 — Coordinator 스팟체크 scanner.py:43/git_history.py:87/manifests.py:62 일치), 오염 0건(문서+보고서), README 무수정(진입점 부재 판단 수락), worker 결정 7건 수락. 행 번호 인용 관례 수락(기존 §9 동일 한계)
- 2026-12-27: P3-4 settlement (3ad28b7) — 오케스트레이션 서비스+5 fixture 검증 3파일(신규 23 tests, 전역 409 passed+4 skipped 독립 재실행 일치), 오염 0건(소스 3파일 스캔 클린 — 보고서 내 CJK 3건+한영 혼입 2건은 settlement 중 수정 후 커밋), worker 결정 10건 수락. Windows write_text LF→CRLF 변환이 바이트 ground truth를 흐리는 함정 실측 발견·수정(정확 바이트 기록). 계승: local_path divergence/read_failed 가시성/other_extensions 미영속화/FK PRAGMA 공백
- 2026-12-27: P3-3.1 settlement (c69c677) — runner UTF-8 픽스(+9줄: encoding="utf-8"+errors="replace"), 수정 전 실패 실측(KeyError/빈 문자열 단정) + 기제 규명(cp949 reader-thread UnicodeDecodeError → 빈 stdout) + git for Windows `commit -F` 바이트 재인코딩 실측(E9→C3 A9) → plumbing 픽스처, 전역 386 passed+4 skipped 독립 재실행 일치, 오염 0건. P2-3 클론 경로 등 run_git 소비자는 자동 수혜
- 2026-12-27: P3-3 settlement (070a58a) — 탐지기(facts/manifests/documentation/testing/ci)+git 이력 수집기 13파일, 신규 120 tests·전역 383 passed+4 skipped 독립 재실행 일치, 오염 0건, worker 결정 10건 수락. **P2-1 runner UTF-8 버그 실발견**(cp949 디코드 → 거짓 빈 커밋 사실) — P3-3은 executor 우회(방어 심층으로 유지), runner 수정은 P3-3.1 마이크로 태스크로 디스패치
- 2026-12-27: P3-2 settlement (300fcb1) — 스캐너 코어 8파일(트리·한도·언어·junction 보강), 전체 pytest 263 passed+4 skipped 독립 재실행 일치, 오염 0건, worker 결정 16건 전부 수락(BINARY_EXTENSIONS/read_failed 확장/junction 테스트/상대 POSIX 출력)
- 2026-12-27: P3-1 settlement (b916bb1) — Analysis 도메인+마이그레이션 2fa00e246106+영속화 헬퍼 7파일, subset pytest 21 passed + alembic upgrade/downgrade round trip + scoped ruff 독립 검증, 오염 0건, 편차 2건 수락(env.py registration / utc_now_naive import), worker 결정 11건 수락
- 2026-12-27: Phase 2 완료 — QA APPROVED(2619787) + push(04bab0b..2fcc97d) + CI run 52085870322 green(pytest 194 passed **0 skipped** — symlink 테스트 CI ubuntu 실실행 통과, vitest 76/76, build ✓)
- 2026-12-27: P2-5 QA settlement — 발견 8건 비차단 기록, 발견 6(subprocess 키워드 범위) 수락: 실행은 runner.py:127 전용 실증
- 2026-12-27: P2-4 (8c27d68)·P2-3 (3b8e927)·P2-1 (ebeebdd)·P2-2 (9536870) settlement — Phase 2 Wave 1–4 완료
- 2026-12-27: Phase 2 체크포인트 + Phase 3 착수 — §7.4 결정 10건(64a9d3b), §1 갱신, Run 생성, Wave 1 스펙 2건
- 2026-12-27: Phase 1 완료 — QA APPROVED(12b6f7b) + push + CI run 52082614708 green
- 2026-12-21: Phase 0 완료·검증 — QA APPROVED + push(16커밋) + CI 첫 run green(20/20 step)