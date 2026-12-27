# Phase 5-7: QA 게이트 — 전 스택 검증 + 안전 감사 + 평가 규율 확인 (QA) — QA Report

- Task ID: task_91b22b560e1f
- Dispatch ID: ctx_6c7709610465
- Report outcome: SUCCEEDED
- Date: 2026-12-27
- Verdict: **APPROVED**

## Summary

Phase 5 전체(커밋 2f2b6c7 / b90f74e / 930b244 / e875439 / 0f39285 + 문서 b6572ec,
확정 트리 HEAD `24cd81b`)를 7개 영역에서 독립 검증했다. 워커 주장("통과했습니다")을
수용하지 않고 전부 직접 재실행·재관측했다: 커맨드 계약 8종(backend 4 + frontend 4)
전부 exit 0, pytest **593 passed + 4 skipped**(P5-5/P5-6 기준선과 정확 일치, skip 4건
= symlink WinError 1314 관례 `-rs` 실측 확인 — P3-6/P4-6와 동일 4건·동일 사유),
frontend **76/76**(기준선 유지). 안전 규칙 감사: shell=True 실사용 0, subprocess 지점
P2/P3 4파일 불변(Phase 5 신규 0), 토큰/API key 로깅 0(`self._api_key` private +
debug 로그 model/finish_reason/usage만 + snippet 200자 마스킹 — 테스트 2종 고정),
읽기 전용 git 명령만(READ_ONLY_COMMANDS 5종 불변, Phase 5 파일 run_git 호출 0),
저장소 코드 실행 0, 네트워크 0(테스트 전부 MockTransport/MagicMock seam), GitHub 쓰기
0, 시크릿 0(.env* gitignore + diff 스캔 2매치 = 합성 마스킹 canary뿐). 평가/Evidence
규율 감사: score NULL=보류 4층 일치(DATA_MODEL :102/schemas/persistence/테스트),
Evidence 참조 3중 검증(존재·malformed/Repository/AnalysisRun 격리 — 테스트 8건),
prompt_version 성공 시만 기록(실패 경로 테스트 고정), append-only 재평가(기존 run
불변 테스트 고정), 컨텍스트 excerpt/content_hash 제외(소스 코드 없음), availability
규율(None vs 확실한 부정), 품질·신뢰도 분리 전부 코드+테스트 실측 확인. 완료 조건
:147-152 6건 판정 — :148/:149/:150/:152 충족, :147/:151 오너 대기 정직 기록 확인
(충족 주장 0). §12 사실 스팟체크: 행번호 인용 16+지점·커밋 해시 5건·테스트 104건
(파일별 20+22+20+8+15+10+9)·대조표 데이터 33행·pure insertion(+262/-0) 전부 일치.
오염 스캔(UTF-8 명시 디코드, 수정된 regex + 양성/음성 대조): 32파일 한자/가나/키릴/
태국문/ZWSP **0건**. 크로스-phase 일관성: alembic 체인 단선(단일 head
`023842aaa24a`), RUNNING 계약 정합, 기준선 추이 6보고서 대조, frontend 무변경 전부
확인. **blocking finding 0건** — verdict APPROVED.

## 검증 방법

- 전 검증은 이 QA 워커가 직접 실행(워커 보고서의 재실행 지시 준수). cwd: `backend/`
  (파이썬 계약) · `frontend/`(node 계약) · 저장소 루트(git/diff/문서).
- 상수 검증은 텍스트 grep이 아니라 **모듈 상수 읽기 + 행번호 sed 대조**(§12 인용
  지점 전수 스팟체크)로 독립 확인했다.
- 오염 스캔은 cp949 파이프 오탐 교훈(P3-5/P3-6/P4-6)대로 **UTF-8 명시 디코드**
  스크립트로 실행(문자 분류: ASCII/Hangul/한자 CJK/가나/키릴/태국문/ZWSP + 기타 기호
  별도 버킷). **양성/음성 대조 포함**(P5-6 관행) — 대조에서 첫 버전 스크립트의 키릴
  범위 결함을 발견·수정 후 전량 재스캔(비차단 노트 3).
- alembic 검증은 읽기 방향 실측만(`heads` + revision 파일 대조) — P3-6/P4-6 관행
  (로컬 DB 재상태 변경 폭 최소화; round trip은 P5-5 보고서 증거 인용).
- 코드 수정 없음 — 산출물은 본 보고서 1건뿐(`git status`상 저장소 트리 무변경: 유일한
  변경은 `.orca/state/CURRENT_TASK.md` Orca 런타임 상태뿐 — P4-6 관행과 동일, QA 편집
  아님). 오염 스캔 스크립트는 저장소 외부scratch 디렉터리에 두었다.

---

## 영역 1 — 커맨드 계약 전체 재실행 (8종, 전부 exit 0 기대)

### backend (cwd `backend/`, 프로젝트 환경 `.venv` Python)

| # | Command | 기대(QA 스펙) | 실측 관측 | Exit |
|---|---|---|---|---|
| 1 | `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | exit 0 | exit 0 — 설치 완료(pip 업그레이드 notice만, 의존성 변경 없음) | 0 |
| 2 | `.venv/Scripts/ruff.exe check .` | exit 0 | `All checks passed!` | 0 |
| 3 | `.venv/Scripts/ruff.exe format --check .` | exit 0 | `106 files already formatted` — §12.3(106)·P5-5 보고서(106)와 일치 | 0 |
| 4 | `.venv/Scripts/python.exe -m pytest` | **593 passed + 4 skipped** | `593 passed, 4 skipped, 1 warning in 30.02s` — **정확 일치**(P5-6 기준선) | 0 |

- skip 4건 실측 근거(`pytest -q -rs` 재실행 — P3-6/P4-6 관행): `test_file_scanner.py:179/:199/:216`
  + `test_workspace_paths.py:135` — 전부 "OS refuses symlink creation (Windows without
  developer mode)"(WinError 1314 관례). **P3-6/P4-6 QA와 동일 4건·동일 사유** — Phase 5
  신규 테스트는 skip 0. CI ubuntu에서는 0 skipped 기대와 정합.
- warning 1건은 기존 fastapi/starlette TestClient httpx2 deprecation(무관, §7.2 결정 10
  계승 — P3-6/P4-6 영역 1과 동일).
- 소요 시간 변동(30.02s/-rs 27.51s vs P5-6 21.19s)은 머신 부하 변동 — 카운트 일치,
  판정 무영향.

### frontend (cwd `frontend/` — Phase 5 무변경이나 계약 전체성 위해 실행)

| # | Command | 기대 | 실측 관측 | Exit |
|---|---|---|---|---|
| 5 | `npm ci` | exit 0 | exit 0 — `found 0 vulnerabilities` | 0 |
| 6 | `npm run lint` (oxlint) | exit 0 | exit 0 — finding 출력 없음 | 0 |
| 7 | `npm test` (vitest run) | **76/76** | `Test Files 6 passed (6) / Tests 76 passed (76)` — **정확 일치** | 0 |
| 8 | `npm run build` (vite) | exit 0 | `✓ built in 153ms` (dist 3파일) | 0 |

**판정: PASS** — 기대값과 실제값 전 항목 일치(593+4 / 76/76 정확 일치, 8종 전부 exit 0).

---

## 영역 2 — 안전 규칙 감사 (AGENTS.md safety + §7.4/§7.5, Phase 5 diff 전수)

Phase 5 diff 범위 실측: `git diff --name-only f27c83e..HEAD -- backend/` = 24파일
(소스 17 + 테스트 7), `git diff --stat` = **+4,550 insertions / 3 deletions** — 삭제
3행은 env.py 주석 재기술(3행→4행)뿐이고 나머지 23파일은 순증신규(env.py는 import
1줄 + 주석 갱신 — P5-5 보고서 주장과 일치).

| 점검 | 방법 | 실측 결과 |
|---|---|---|
| `shell=True` 실사용 0건 | app/ 전체 grep | **실사용 0건** — 유일한 소스 매치는 금지 문구 독스트링(runner.py:4; .pyc 바이너리 캐시 매치는 소스 아님). P2-1 runner는 argument array 관행 + `shell=False` 명시(runner.py:148) — P3-6/P4-6 분류 그대로 |
| subprocess 지점 confinement | app/ 전체 grep | 실행 지점 파일 **4곳 불변**: runner.py(유일한 git 실행 confinement) + git/__init__.py + analyzers/git_history.py(`_utf8_executor` — P3-3 결정 6 공개 기록 방어 심층) + services/repository_clone.py(P2). **Phase 5 파일(run_git/subprocess 호출) 신규 0건** — evaluation/services/evaluation_*/llm/domain grep 무매치 |
| 토큰/API key 로깅 0건 | LLM 계층 전수 read + 테스트 | `self._api_key` private(client.py:68 — 독스트링 :53/:67 "never log, never interpolate into messages"), 유일한 log 지점 = `logger.debug`(client.py:212 — model/finish_reason/usage만, 시크릿·응답 내용 없음), 파싱 실패 snippet 200자 절단 + secret 패턴 `***`(exceptions.py:35 `SNIPPET_LIMIT`/:38-42 `_mask_snippet`), 테스트 2종 고정: `test_api_key_never_appears_in_errors_or_logs`(test_llm_adapter.py:355) + `test_parse_error_masks_echoed_api_key`(:287) |
| 실제 LLM 엔드포인트 호출 0건(테스트) | 7파일 seam grep + read | `make_client` 헬퍼(test_llm_adapter.py:55-64) = `httpx.MockTransport(handler)`(독스트링 "no real endpoint calls"); evaluation_execution/evaluation_orchestration = `MagicMock(spec=OpenAIClient)`(5/9지점). transport 미주입 `OpenAIClient()` 생성 2건(:97/:109)은 **속성 단정 전용 초기화 테스트**(chat_completion 호출 없음 — 생성자는 `httpx.Client` 객체 구성만, 네트워크 I/O 0; BASE_URL=`http://llm.test.invalid/v1` .invalid TLD + FAKE_API_KEY 합성 값). 나머지 4파일(context/schema/validation/persistence)은 LLM 무접촉 |
| 읽기 전용 git 명령만 | git_history.py:107-115 read | `READ_ONLY_COMMANDS` frozenset **5종 불변**(rev-parse --verify HEAD / rev-parse --is-inside-work-tree / symbolic-ref --short HEAD / rev-list --count HEAD / log --max-count=20). Phase 5 파일에 run_git 호출 0 — P4-3 validator `cat-file -e` 외 쓰기 명령 없음(P5 재평가는 동일 파이프라인 재사용 — 새 쓰기 경로 0) |
| 저장소 코드 실행 0건 | Phase 5 소스 17종 grep | `exec(`/`eval(`/`os.system`/`os.popen`/`__import__` **0건** — 평가 파이프라인은 정적 파싱/직렬화만(context builder는 observation 문자열 조립, schemas는 shape 검증), 저장소 내용을 실행하지 않음(P3 관행 계승) |
| 네트워크 0건(테스트) | Phase 5 소스+테스트 grep | Phase 5 소스 네트워크 import = **client.py:23 httpx뿐**(어댑터 자체 — 테스트는 전부 MockTransport), evaluation/services/domain 파일 0. 테스트 파일 `requests.`/`urllib.`/`socket.` 호출 0 — `requests.append`(test_llm_adapter.py:308)는 **로컬 리스트 변수**(`requests: list[httpx.Request]`, MockTransport 요청 캡처) |
| GitHub 쓰기 0건(MVP 금지) | Phase 5 diff grep | Phase 5 파일에 GitHub 클라이언트 호출 0 — MVP read-only 규율 무회귀(P1 클라이언트 GET 전용 불변) |
| 시크릿 0건 | git ls-files + diff 패턴 스캔 | 실 `.env`/`frontend/.env` = **gitignore 확인**(`git check-ignore` 매치), 커밋된 것은 `.env.example`×2 placeholder뿐. Phase 5 diff 시크릿 패턴 스캔(ghp_/github_pat_/sk-/AKIA/Bearer/api_key=/secret=/password=/token=) **2매치 = 전부 합성 마스킹 canary**(test_llm_adapter.py 픽스처 `sk-abc123def456`/`supersecrettoken999` + 마스킹 단정 :280-284 — P4-6 "의도적 canary" 분류). 기동 로그 non-secret만(main.py:44-50 — app_env/host/port/llm_enabled). `.env.example` Phase 5 diff = **주석 3행 추가만, 값 변경 0**(P5-1 "주석만 보강" 주장 일치) |

**판정: PASS** — blocking 0건. subprocess 지점 분류는 P3-6 비차단 노트 1/P4-6과 동일
상태 유지(P4-6와 동일: Phase 5 신규 지점 0).

---

## 영역 3 — 평가/Evidence 규율 감사 (Phase 5 고유 — ARCHITECTURE §6/§10 + DATA_MODEL §2)

| 점검 | 방법 | 실측 결과 |
|---|---|---|
| score NULL = 보류, 0점 아님 | 4층 대조 | **문서**: DATA_MODEL :102 원문("`null`은 0점이 아니라 평가 불가를 의미합니다") + **스키마**: schemas.py:41-46(`score: int \| None` default None, ge=0/le=100, 독스트링 "None expresses a *deferred judgement*... the score is omitted rather than fabricated") + **저장 경로**: evaluation_persistence.py:98(`score=item.score` verbatim — None 보존, 독스트링 :70 "None = deferred judgement, not zero") + **테스트 고정**: `test_save_evaluation_result_deferred_judgement_score_is_null`(test_evaluation_persistence.py:225 — `row.score is None` 단정 :240, :177 주석 "deferred judgement — not zero"). 0점 치환 경로 0건 |
| evidence_ids ≥1 필수 + 참조 검증 3중 | schemas/validation/execution read + 테스트 8건 | 스키마: Field required(:48-50) + 빈 리스트 거부 validator(:75-80). 검증(validation.py:66-86): **존재** — malformed 문자열도 동일 거부(:69-72 — lookup map에 resolve될 수 없음), **Repository 격리**(:76-80 repository_id 일치), **AnalysisRun 격리**(:82-86 analysis_run_id 일치 — ARCHITECTURE §6 서버 검증 규칙 3-4 :221-222). str↔UUID normalization(:66 `str(evidence.id)` 키 — context.py:161 `"id": str(item.id)` emit과 정확 일치, worker 결정 2). execution 래핑(:121-124). 테스트 8건(test_evidence_validation.py:95-210 — valid/unknown/malformed/cross-repo/cross-run/one-invalid-among-many/result 거부/result 통과) 104건 배치 재실행 통과 |
| prompt_version 성공 시만 기록 | execution.py read + 테스트 | execution.py:130 `analysis_run.prompt_version = PROMPT_VERSION` — 3중 실패 경로(LLM :107-110/schema :114-117/validation :121-124)가 모두 **먼저 raise**하므로 실패 시 도달 불가(독스트링 :126-129 "Set only on success"). 테스트 고정: `test_execute_evaluation_records_prompt_version`(test_evaluation_execution.py:222) + `test_prompt_version_not_recorded_when_execution_fails`(:233) — worker 결정 8(P5-4) 반영 |
| append-only 재평가 | orchestration read + 테스트 | evaluation_orchestration.py:152 `run_analysis`(P3-4 무수정 조립)가 **새 run 생성** — 기존 run/평가 수정 경로 0(평가 모듈의 run.status 사용 = 읽기 전용 :155 비교 + 로그). 테스트 고정: `test_reevaluate_repository_never_modifies_existing_runs`(test_evaluation_orchestration.py:266). 부수 규약: FAILED run 평가 생략(:155-162 `analysis_failed`), 빈 evidence 생략(:167-177 `no_evidence`), EvaluationExecutionError 무포장 전파(:185 — try/except 없음), ReevaluationError는 save 실패만 + rollback 선행(:190-202), 로그는 run id/status/reason/건수만(:156-161/:171-176/:204-209) |
| 컨텍스트에 소스 코드 없음 | context.py/prompts.py read + 테스트 | context.py:26-27/:154 — evidence 절에서 **excerpt/content_hash 제외**(분석기 생성 observation만 전달, ARCHITECTURE §10), 테스트 `test_evidence_section_excludes_excerpt`(P5-2). system prompt는 고정 상수(`EVALUATION_SYSTEM_PROMPT` — prompts.py:26), 컨텍스트는 `build_evaluation_messages`(prompts.py:57)에서 json.dumps 직렬화 후 user 메시지 **데이터로만** 전달 — 저장소 내용(무신뢰 입력)의 지시문은 system prompt에 도달하지 않음(테스트 `test_build_evaluation_messages_system_and_user`/`test_execute_evaluation_sends_prompt_and_context_as_data`) |
| LLM 출력 무신뢰 취급 | client.py/execution.py read | client.py:195-205 — `choices[0].message.content` 등이 **문자열로만 추출**(non-string content → LLMParseError :202-205, shape 실패 → :197-200), 그 이상은 사실로 취급되지 않음. execution.py:112-117 — `response.content`는 schema 파싱 + Evidence 검증 **통과분만** 결과로 사용(도킹 전 사용 0) |
| availability 규율 계승 | context.py read + 테스트 | context.py:112 — `availability not in (_PRESENT, _ABSENT)` → **None**(UNKNOWN/NOT_APPLICABLE/missing — 부정 사실 제작 금지, 독스트링 :105-112 §7.4 결정 3 인용), ABSENT = 확실한 부정 사실(:108-109). 테스트 `test_unknown_fact_yields_none_not_negative`/`test_absent_fact_yields_definitive_negative`(P5-2) 고정 |
| 품질과 신뢰도 분리 | schemas.py read | confidence_label = `high\|medium\|low` 3단계 어휘(schemas.py:51-53) — 점수와 독립 어휘, 독스트링 :14-16 "Quality stays separate from confidence — the score never encodes confidence"(ARCHITECTURE §6). 영속화 측 소문자→대문자 변환 + `validate_confidence_label` fast-fail(persistence :92-93, DATA_MODEL :97 HIGH/MEDIUM/LOW) |

**판정: PASS** — 평가/Evidence 규율 위반 0건.

---

## 영역 4 — Phase 5 완료 조건 판정 (DEVELOPMENT_PLAN :147-152)

| 행 | 완료 조건 | 판정 | 독립 근거(실측) |
|---|---|---|---|
| :147 | 로컬 LLM 엔드포인트 연결 | **오너 대기 — 정직성 확인** | 엔드포인트 환경 필요(acceptance 활동). 문서·보고서가 충족을 주장하지 않음을 확인: §12.3 ":147...는 로컬 엔드포인트 환경이 필요하다 — 오너 대기(§12.4)" + §12.4 "실제 LLM 엔드포인트 + 실 저장소가 필요한 acceptance 활동으로 구현 태스크 범위 밖" + P5-1 보고서 Risks "no local LLM in this environment". 충족 주장 0건 — 정직한 대기 기록 |
| :148 | JSON 형식 오류 처리 | **충족** | `LLMParseError`(non-JSON/shape 실패 → snippet 200자 절단 + secret 패턴 `***` 마스킹 — exceptions.py:35/:38-42) + P5-1 테스트(`test_parse_error_snippet_masks_secret_patterns`/`test_parse_error_masks_echoed_api_key`/`test_non_json_response_maps_to_parse_error`) + P5-4 스키마 파싱 실패 래핑(`"Schema parsing failed: …"` — execution.py:114-117, 테스트 `test_invalid_json_response_wrapped`/`test_schema_violation_response_wrapped`) |
| :149 | 존재하지 않는 Evidence 참조 차단 | **충족** | `validate_evidence_references` 3중 검사(존재 — malformed 동일 거부/Repository/AnalysisRun 격리, validation.py:66-86) + 테스트 8건(영역 3 참조) 재실행 통과 + execution 래핑(`"Evidence validation failed: …"` — 테스트 `test_unknown_evidence_id_wrapped`) |
| :150 | 근거 부족 시 점수 생략 또는 보류 | **충족** | score None=보류 4층 일치(영역 3) + `has_deferred_judgement`(execution.py:135-142 — any score=None, Phase 6 review-needed 매핑 독스트링) + 테스트 `test_has_deferred_judgement_true_when_score_is_none`/false variant + `get_missing_information_summary`(보류 사유 수집) |
| :151 | 최소 5개 서로 다른 성격의 레포 평가 | **오너 대기 — 정직성 확인** | 실 엔드포인트 + 실 저장소 필요(acceptance 활동). §12.4 + P5-5 보고서 Risks "본 태스크(영속화·재평가 구현) 범위 밖" — 충족 주장 0건, :147과 동일 기준 정직 대기 |
| :152 | 모델 미연결 시 정적 분석 기능은 정상 동작 | **충족 (증명)** | ① `run_analysis` 서명 = `(session, settings, repository_id)`(analysis_orchestration.py:496-498 — **llm_client 매개변수 없음**, LLM 비의존) + ② 이 환경에 로컬 LLM 엔드포인트 없음(P5-1 Risks)에서 **593+4 전부 통과**(QA 직접 재실행 2회) + ③ Phase 5 테스트 104건 전부 MockTransport/MagicMock seam = LLM 없어도 정적 분석 + 영속화 + 평가 조립이 정상이라는 증명. evaluation_orchestration.py:30-34 설계 근거 4와 정합("the completion criterion ... is already satisfied by run_analysis (LLM-independent, P3-4)") |

§12.3 "완료 조건 매핑" 단락과 본 독립 판정을 행별 대조 — 서술 전부 일치(문서 주장과
실측 간 불일치 0건).

**판정: PASS** — 충족 4건(:148/:149/:150/:152) + 오너 대기 정직 기록 2건(:147/:151).

---

## 영역 5 — §12 문서 사실 스팟체크 (P5-6 산출물 — 대표 표본, 전부 실측)

| 점검 | 방법 | 실측 결과 |
|---|---|---|
| 상수 행번호 인용(스펙 요구 ≥5 — **16+지점 확인**) | sed 행 대조 | config.py :34-39(키 5종·기본값 — llm_base_url=`http://127.0.0.1:11434/v1`/llm_api_key=`local`/llm_model=`""`/llm_timeout_seconds=120/llm_enabled=False) ✓ · client.py :37(CHAT_COMPLETIONS_PATH)/:39(DEFAULT_TEMPERATURE=0.7)/:66(self.model)/:68(self._api_key)/:77(chat_completion) ✓ · limits.py :21(MAX_EVIDENCE_ITEMS=50)/:31(MAX_FACTS_PER_CATEGORY=10) ✓ · prompts.py :23(PROMPT_VERSION="eval-v1")/:26(EVALUATION_SYSTEM_PROMPT)/:57(build_evaluation_messages) ✓ · schemas.py :35/:83 ✓ · validation.py :89 ✓ · execution.py :65/:135/:145/:157 ✓ · context.py :161/:399/:422-423 ✓ · evaluation_persistence.py :60/:117 ✓ · evaluation_orchestration.py :116 ✓ · domain/evaluation/models.py :11-22(R3/R4 docstring)/:68(class Evaluation) ✓ · analysis/models.py :126-129(버전 컬럼 4종) ✓ · analysis_orchestration.py :496(run_analysis) ✓ · analysis_persistence.py :84 ✓ · main.py :25(라우터 import — evaluation 언급 0)/:44-50(기동 로그) ✓ · exceptions.py :35(SNIPPET_LIMIT=200) ✓ — **전부 일치** |
| 커밋 해시 5건 | `git log --oneline` 대조 | P5-1 `2f2b6c7` · P5-2 `b90f74e` · P5-3 `930b244` · P5-4 `e875439` · P5-5 `0f39285` — 전부 존재·메시지 일치(+ §12 커밋 `b6572ec`, 상태 `24cd81b` 확인) |
| 테스트 수치(Phase 5 7파일 합 104건) | 일괄 실행 + 파일별 collect | 7파일 일괄 `104 passed in 5.19s` exit 0 + 파일별 `--collect-only` 개별 관측: test_llm_adapter **20** + test_context_builder **22** + test_output_schema **20** + test_evidence_validation **8** + test_evaluation_execution **15** + test_evaluation_persistence **10** + test_evaluation_orchestration **9** = **104** — §12.3 내역과 정확 일치 |
| 인용 대조표 행 수(데이터 33행) | awk + grep 카운트 | `awk '/^## 인용 출처/,0' \| grep -c '^| '` = **34** = 헤더 1 + **데이터 33행**(기존 26 + 신규 7) — P5-6 주장 일치 |
| §12 pure insertion(+262/-0) | b6572ec diff 대조 | `git show b6572ec --stat`: DEVELOPMENT.md **+262/-0**(커밋 전체 삭제행 0 — `grep -c '^-[^-]'` = 0; 커밋의 또 다른 파일은 P5-6 보고서 161행) + H2 `grep -c '^## '` = **13**(12→13) · H3 = **8**(§11의 4 + §12의 4) — P5-6 주장 전부 일치 |
| .env.example 행번호 인용(:14-22) | sed 대조 | :14(LLM 절 주석)/:15-16(key 주석)/:17(LLM_BASE_URL)/:18(LLM_API_KEY)/:19(model 주석)/:20(LLM_MODEL)/:21(LLM_TIMEOUT_SECONDS)/:22(LLM_ENABLED) — §12.2 표의 행 인용 전부 일치 |
| pytest 기준선 수치 | 영역 1 재실행 | §12.3 인용 `593 passed, 4 skipped, 1 warning`(P5-6 실행 21.19s) — QA 재실행에서 카운트 동일 관측(30.02s/27.51s — 시간만 변동, 정상) |

**판정: PASS** — §12 사실 스팟체크 전부 일치(문서 수치 조작 0건).

---

## 영역 6 — 크로스-phase 일관성 감사

| 점검 | 방법 | 실측 결과 |
|---|---|---|
| alembic 체인(단선, head 유일) | revision 파일 read + `alembic heads` 실측 | `fdd62b51799c`(baseline, down=None) → `28f5a548b0c3`(repositories) → `2fa00e246106`(analysis) → `ad7dcf45b38f`(evidence) → **`023842aaa24a`**(evaluations) — 5파일 체인 단절/분기 없음, `alembic heads` = **단일 head** `023842aaa24a (head)`. env.py registration import = P3-1/P4-1 선례 수락 지점(+1줄 Evaluation 등록). 가역성은 P5-5 보고서 round trip 증거(upgrade→check→downgrade -1→upgrade) 인용 — QA는 읽기 방향만(P3-6/P4-6 관행) |
| run status 계약(RUNNING 생성/terminal 전파 — P3-1) ↔ P5-5 조립 정합 | orchestration/persistence read | run 생성 = `create_analysis_run(session, repository_id, status="RUNNING")`(analysis_orchestration.py:523), `finish_analysis_run`은 RUNNING 소스만 허용(analysis_persistence.py:14-15/:99 — "no indiscriminate transitions outside RUNNING"). P5-5 `reevaluate_repository`는 run_analysis를 조립만 해 재사용(:152)하고 **평가 모듈은 run.status에 쓰기를 0회**(읽기 전용 :155 FAILED 비교 + 로그) — "평가 실패가 run 상태를 덮어쓰지 않음"(설계 근거 2) 정합 |
| 테스트 기준선 추이(보고서 간 대조) | 6보고서 §Verification 대조 | 489+4(P4-4/P4-6 QA) → 509+4(P5-1 +20) → 531+4(P5-2 +22) → 559+4(P5-3 +28) → 574+4(P5-4 +15) → **593+4**(P5-5 +19/P5-6) — 보고서 간 수치 전부 일치, 현재 593+4는 QA 직접 재실행 2회로 확인 |
| frontend 무변경(Phase 5 범위) | `git log f27c83e..HEAD -- frontend/` | 출력 **0건** — Phase 5 전 범위에서 frontend 파일 변경 0. 부속 확인: `backend/pyproject.toml`·`.github/**` 변경 0(§12.3 "§4 계약 무변경" 주장 일치 — 커맨드 계약 관련 파일 무변경) |
| Phase 5 diff 순증성 | `git diff --stat` | 24파일 **+4,550/−3** — 삭제 3행 = env.py 주석 재기술(3행→4행)뿐, 나머지 23파일 순증신규. 무관 삭제 0 |
| runner/clone 경로 무접촉 | Phase 5 diff 대조 | Phase 5 diff에 runner.py/test_git_runner.py/git_history.py/repository_clone.py **0건** — subprocess 지점 4파일(P2/P3) 무회귀, READ_ONLY_COMMANDS 5종 불변(영역 2) |

**판정: PASS** — 크로스-phase 계약 일관성 위반 0건.

---

## 영역 7 — 오염 스캔 (UTF-8 명시 디코드 — cp949 오탐 교훈 적용)

스크립트: 문자 분류(한자 CJK U+4E00-9FFF/Ext-A U+3400-4DBF/Compat F900-FAFF · 가나
U+3040-30FF · 키릴 U+0400-04FF · 태국문 U+0E00-0E7F · ZWSP U+200B = 오염 기준 /
Hangul = 허용 / 기타 기호 = 별도 review 버킷). 오염 기준 = P3-5/P3-6/P4-6 관행.
**양성/음성 대조 포함**(P5-6 관행): 양성(한자+가나+키릴+태국문 혼합) → 9문자 감지
(exit 2), 음성(순 한글) → 0 — 패턴이 한글을 오탐하지 않음 확인.

| 스캔 대상 | 실측 결과 |
|---|---|
| 소스: Phase 5 소스 17파일(env.py 포함 — 실효 diff 24건 전수, 스펙 열거 "8파일"은 근사치, Worker 결정 2) | **오염 0건 CLEAN** — 한자/가나/키릴/태국문/ZWSP 0. 소스 내 Hangul 유일 = evaluation_orchestration.py 8자(docstring :3 태스크 제목 원문 인용 "결과 저장 및 재평가" — 정당한 Hangul 스크립트, P3-6 관행). 기타 기호 관측: em dash(U+2014)·§·en dash 등 표준 문부 기호 |
| 테스트: Phase 5 테스트 7파일 | **오염 0건 CLEAN** — 한자/가나/키릴 0. 기타: em dash뿐(테스트 내 Hangul 0) |
| 보고서: P5-1~P5-6 6건 전수 | **오염 0건 CLEAN** — 한자/가나/키릴 0. 기타: §··—·↔·…·≤·①②③(circled digits) — P3-6/P4-6 비차단 노트 2와 동일 분류(보고서는 Orca 상태 산출물) |
| 문서: `docs/DEVELOPMENT.md` 전체(§12 추가분 포함 — 1,064행) | **오염 0건 CLEAN** — 한자/가나/키릴/태국문/ZWSP 0(Hangul 12,223자 = 기존 한국어 본문). 기타: §(211)··(171)·—(332)·–·…·↔·≤·≥·①②③ — 기존 문서 관행과 동일 계열 표준 문부/수학 기호 |
| 상태: CURRENT_TASK.md + STATE.md | **오염 0건 CLEAN** — 한자/가나/키릴 0(기호 관측만) |

**판정: PASS** — 오염 0건(기준: 한자/가나/키릴/태국문/ZWSP 혼입). garble 단어
(CJK 포함 한자어)는 CJK 문자 스캔으로 커버 — CJK 0건 = CJK 포함 garble 없음.
총 스캔 **33파일**(소스 17(env.py 포함) + 테스트 7 + 보고서 6 + 문서 1 + 상태 2) 전부 CLEAN.

**투명성 노트(Worker 결정 3)**: 첫 버전 스캔 스크립트가 키릴 범위를 U+0480 시작으로
기재(리터럴 문자 모호) — **양성 대조가 결함을 적발**(키릴 혼합 문자열 미감지) → 명시 `\u`
이스케이프로 교정 후 **전량 재스캔**(결과 동일 0건). 또한 cp949 콘솔 출력
UnicodeEncodeError가 P4-6 노트 6a대로 재발 — 출력 ASCII화로 교정(파일 읽기는 처음부터
UTF-8 명시 디코드라 스캔 결과 무영향).

---

## Findings

### Blocking — 0건

없음. Phase 5 체크포인트 진행 저해 사항 관측 안 됨.

### Non-blocking (adjudicated — 기록만)

1. **스펙 task ID 참조 불일치**: QA 스펙이 P3-6 보고서를 `task_7cd339250e5c-qa.md`로
   인용하나 실제 P3-6 QA 보고서는 **`task_5fbed737f25d-qa.md`**(commit 936b139
   "docs: record Phase 3 QA gate report — APPROVED (Phase 3-6)")이다. 선례 내용
   (검증 표 형식·안전 감사 항목·판정 기준)은 동일 파일에서 미러했다. adjudication:
   기록만 — 후속 스펙의 task ID 참조 정확성 점검 가치(Coordinator).
2. **스펙 오염 열거 "소스 8파일" vs 실효 24파일**: 스펙 §7의 열거(domain/evaluation,
   services/evaluation_*, evaluation 모듈 5종)는 실제 diff(소스 17 + 테스트 7 = 24파일
   — evaluation 모듈은 7파일: __init__ 포함)의 근사 열거이다. adjudication: QA는 전수
   33파일 스캔으로 커버리지를 확장했다(P4-6 노트 3 동일 처리) — 전부 CLEAN이므로
   판정 무영향. 기록만.
3. **QA 절차 노트(투명성)**: (a) 오염 스캔 스크립트 키릴 범위 결함(U+0480 시작)을
   양성 대조로 발견·수정 후 전량 재스캔(영역 7 노트) — 대조 관행의 가치 증명.
   (b) cp949 콘솔 UnicodeEncodeError 재발(P4-6 노트 6a) — ASCII 출력 교정. (c)
   대조 파일 첫 작성은 POSIX sh printf의 `\u` 미해석으로 무효 — Write 도구로 재작성
   후 검증. 판정에 영향 없음(최종 스캔 0건, 대조 유효성 확인).
4. **기호 관측(문서 + 보고서 + 소스 주석)**: §12 추가분 및 보고서의 ①②③·dash·↔·≤·≥·
   →·…·§·· — 오염 기준(한자/가나/키릴/태국문/ZWSP) 전수 0건 통과. P3-6 비차단 노트 2/
   P4-6 노트 2와 동일 분류(상태 산출물/문서의 표준 문부·수학 기호는 본문 내용이지
   혼입 아님). adjudication: 기록만 이월 — 규칙 대상 범위 명확화 필요 시 Coordinator
   판단.
5. **계승 한계 재확인(신규 발견 아님, 문서화 확인)**: `model_identifier` 빈 문자열
   경계(llm_model 미설정 시 "" — P5-5 ruling, Phase 7 트리거 설정 검증으로 수렴),
   R1(extra="forbid" 보류)/R2(rule-2/5 후속 예약)/R3(missing_information_json)/
   R4(grade NULL) PROJECT_CONTEXT 기록 대기, 프로덕션 FK PRAGMA 공백(P0-5 계승),
   재평가 end-to-end 검증은 엔드포인트 환경 필요(P5-5 Risks), symlink 테스트 4건은
   이 머신 skip(1314 관례 — CI ubuntu 실실행이 최종 확인 경로). adjudication: 전부
   기존 기록 이월 항목 그대로 — Phase 5 QA와 무관.

---

## Verdict

# **APPROVED**

Phase 5 전체(커밋 5건: 2f2b6c7/b90f74e/930b244/e875439/0f39285 + 문서 b6572ec, 확정
트리 24cd81b)가 독립 검증에서 전부 통과했다: 커맨드 계약 8종 exit 0(593+4 / 76/76
기대값 정확 일치, skip 4건 P3-6/P4-6 동일), 안전 규칙 위반 0(shell=True 실사용 0·
subprocess 지점 P2/P3 불변+Phase 5 신규 0·토큰/API key 로깅 0·읽기 전용 git만·코드
실행 0·네트워크 0·GitHub 쓰기 0·시크릿 0), 평가/Evidence 규율 위반 0(score NULL=보류
4층 일치·Evidence 참조 3중 검증·prompt_version 성공 시만·append-only 재평가·컨텍스트
소스 코드 없음·availability 규율·품질/신뢰도 분리), 완료 조건 :147-152 판정(충족 4건
:148/:149/:150/:152 + 오너 대기 정직 기록 2건 :147/:151 — 충족 주장 0), §12 사실
스팟체크 전부 일치(행번호 16+지점·커밋 5건·테스트 104건·대조표 33행·pure
insertion +262/-0), 오염 0건(33파일 전수 CLEAN, 대조 검증 포함), 크로스-phase 일관성
위반 0(alembic 단선·RUNNING 계약 정합·기준선 추이 대조·frontend 무변경·diff 순증
+4,550/−3 분해 일치). blocking finding 0건 — Phase 5 체크포인트(PROJECT_CONTEXT §7.6
기록 + §1 갱신 + push + 오너 보고서) 진행 권장. non-blocking 5건은 adjudicated 이월
기록으로 본 보고서에 남긴다.

## Risks and limitations

- 본 QA는 **정적 감사 + 테스트 재실행** 기반이다 — 프로덕션 동시 부하, 장시간 실행,
  비-Windows 플랫폼(CI ubuntu는 스펙이 별도 관측 범위)은 관측하지 않았다. symlink
  테스트 4건은 이 머신에서 skip(1314 관례)이라 CI ubuntu 실실행이 최종 확인 경로이다
  (P3-6/P4-6과 동일 한계).
- alembic 검증은 읽기 방향(`heads` + revision 대조)만 실측했다 — downgrade round
  trip은 P5-5 보고서 증거를 인용(P3-6/P4-6 관행: 로컬 DB 재상태 변경 폭 최소화).
- 완료 조건 :147/:151은 **오너 대기 항목**이다 — QA는 "정직한 대기 기록"(충족 주장
  부재)만 확인했고 충족 자체는 검증할 수 없었다(로컬 LLM 엔드포인트 + 실 저장소
  환경 필요). :152의 증명은 run_analysis LLM 비의존 + 엔드포인트 없는 환경 593+4
  통과 + mock seam 전제다.
- 오염 스캔의 "혼입" 판정 기준은 P3-5/P3-6/P4-6 관행(한자/가나/키릴/태국문/ZWSP 0건)을
  따랐다 — 기호 관측은 비차단 노트 4에 기록했다. 첫 버전 스크립트의 키릴 범위 결함을
  양성 대조로 적발·수정했음은 영역 7 노트 참조(최종 스캔은 교정 패턴으로 재실행).
- 문서 인용 행번호는 **스팟체크 기반**(16+지점 — 스펙 요구 ≥5) 전수 재검증이 아니다
  (전수 재검증은 P5-6 보고서 §Verification 실측 인용 — QA는 그 표본을 독립 재확인).
- 재평가 end-to-end(실제 파이프라인 + LLM 엔드포인트)는 관측하지 않았다 — 단위 테스트
  (run_analysis monkeypatch seam) 기반으로, P5-5 Risks에 기록된 한계 계승.

## Remaining work

- Coordinator: Phase 5 체크포인트 — PROJECT_CONTEXT §7.6 기록(R1-R5 + P5-1~P5-5
  워커 ruling 일괄 — STATE.md 이월 항목) + §1 갱신 + push(2f2b6c7..현재 전량 미푸시)
  + 오너 보고서(5-repo 완료 조건 로컬 LLM 엔드포인트 필요 + DATA_MODEL fact_key gap
  검토 요청 + GITHUB_METADATA ruling + model_identifier "" 경계 포함). 본 QA 보고서
  commit은 Coordinator 범위(워커 commit/push 금지).
- 비차단 노트 1-5의 장래 정리 판단(노트 1 스펙 참조 정확성, 노트 4 기호 규칙 범위) +
  체크포인트 이월 판정(Coordinator).

## Worker 결정 기록 (스펙 미기재/모호 항목 — smallest reasonable choice, 이의 시 Coordinator 조정)

1. **P3-6 선례 파일 해석**: 스펙이 인용한 `task_7cd339250e5c-qa.md`가 존재하지
   않고, 실제 P3-6 QA 보고서는 `task_5fbed737f25d-qa.md`(936b139)임을 git log로
   확인 — 선례 미러는 실제 파일을 기준으로 수행(불일치는 비차단 노트 1).
2. **오염 스캔 커버리지 확장(스펙 열거 → 실효 전수)**: 스펙 §7의 파일 열거가 실제
   diff와 불일치 — 스펙 근사치로 판단하고 전수 33파일 스캔(P4-6 노트 3 동일 처리).
   전부 CLEAN이라 판정 무영향.
3. **오염 스캔 대조 관행(P5-6 미러) + 결함 투명 기록**: 양성/음성 대조를 실행했고
   양성 대조가 첫 버전 스크립트의 키릴 범위 결함을 적발 — 교정 후 전량 재스캔.
   대조 없는 "0건" 주장의 위험을 줄이는 최소 비용 절차라 판단(Procedure transparency
   — 비차단 노트 3).
4. **pytest 실행 3종(전역 2회 + Phase 5 배치 1회)**: 전역 593+4는 기준선 검증(스펙
   §1), `-rs` 재실행은 skip 동일성 실측(P3-6/P4-6 관행), 7파일 일괄 104는 §12.3
   수치 독립 확인 — 중복 비용 미미(총 ~60s).
5. **alembic 읽기 방향만**: `heads` + revision 파일 대조로 체인 단절 없음 증명 —
   downgrade round trip 미수행(P3-6/P4-6 관행: QA는 로컬 DB 재상태를 변경하지 않음,
   가역성은 P5-5 증거 인용).
6. **§12 스팟체크 표본 확장(스펙 "5건 이상" → 16+지점)**: 스펙이 요구한 최소치
   이상으로 §12가 인용한 전 행번호 지점을 대조했다(영역 5) — 전부 일치, 판정 무영향.