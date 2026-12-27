# Phase 8-5 Comparison API - 트리거 + relations 라우트 (wave 5/8 - Flow C HTTP 표면) - Implementer Report

- Task ID: task_388bdc522cd2
- Dispatch ID: ctx_a88298ccd05b
- Report outcome: SUCCEEDED
- Date: 2026-12-28

## Summary

P8-5로 Flow C(PRD :51-55)를 연결하는 HTTP 표면을 신규 추가했다: `api/routes/comparison.py`(POST /comparisons 동기 트리거 + GET /comparisons 현재 pair relations 목록), `api/schemas/comparison.py`(wire contract 5종 + RelationTypeLiteral), `tests/test_comparison_api.py`(테스트 20개). application 계층(P8-4)은 읽기 전용으로 소비만 했다(compare_repositories / ComparisonOutcome / ComparisonSkip / ComparisonConflictError / list_comparison_relations) - domain/application/persistence/frontend/docs/migration 무접촉, pyproject 의존성 변경 0. 오류 매핑은 스펙 ruling 3 표 전문(404/409/422/502)이며 fixed-message + never-echo 규율을 지켰다. 전체 스위트 877+20=897 passed + 4 skipped로 정확히 일치하고, ruff format 155->158 파일로 증가했다(기대치 일치). commit/push는 수행하지 않았다(Coordinator 영역).

## Files

- `backend/app/api/routes/comparison.py` (신규, 403줄): `POST /comparisons` 동기 트리거(셀프 페어 edge 프리체크 422 -> R5 수렴 게이트 409 x2 -> OpenAIClient 생성(app/ 내 두 번째 생산 지점) -> compare_repositories -> 직렬화) + `GET /comparisons` pair 스코프 목록(존재 확인 404 -> run 해석 미러 -> list_comparison_relations). `_MSG_REPOSITORY_NOT_FOUND`는 analysis 라우터에서 read-only import(reevaluation 선례).
- `backend/app/api/schemas/comparison.py` (신규, 152줄): `ComparisonTriggerRequest` / `ComparisonRelationOut`(8 공개 필드) / `ComparisonSkipOut` / `ComparisonTriggerResponse`(relations+skips) / `ComparisonListResponse`(items+count) + `RelationTypeLiteral`(domain RELATION_TYPES 미러, 테스트 pin).
- `backend/tests/test_comparison_api.py` (신규, 1091줄, 테스트 20개): 게이트 순서 3 + 오류 매핑 5 + happy path 1 + zero-row 1 + list 라우트 8 + 어휘/표면 pin 2.
- `backend/app/main.py` (변경, +5줄): comparison import(alphabetical) + include_router(reevaluation 인접 - 배치 워커 결정) + placement 주석.

무접촉 경로 확인: `git status` = main.py 변경 + 신규 untracked 3파일뿐; frontend/domain/application/persistence/docs/migration 변경 0; pyproject.toml 무수정.

## 설계 결정 (워커 결정 큐 - R-85.10 기록 필수 항목)

### 1. 경로 shape

`/comparisons` 단일 자원에 두 메서드(POST=트리거, GET=목록). Flow C 어휘("comparisons") 제약 하에서 resource-style: comparison은 pair 자원이지 저장소 스코프 액션이 아니다(reevaluation의 `/repositories/{id}/reevaluation`는 저장소 액션이라 경로가 다름). 동기 실행(R-Y4 폴링 거부 규율 + reevaluation R-D2 동기 선례) - background task/polling 없음.

### 2. RELATION_TYPES 미러 메커니즘

`RelationTypeLiteral` = Literal 미러(4값) + drift pin 테스트(`set(get_args(RelationTypeLiteral)) == RELATION_TYPES` - P7-1 W-4 관행). 스키마의 `relation_type`은 이 Literal로 타입(응답 vocabulary pin - UI TypeScript 미러의 원천). `ComparisonSkipOut.reason`은 plain `str`: pinned reason-code 어휘는 app 계층에서 강제되며 API는 verbatim passthrough(코드 발명 금지). API 계층의 domain 상수 import는 허용(domain autonomy는 domain 계층 import만 제약 - 스펙 명시).

### 3. run 해석 재사용 메커니즘 (GET 라우트)

최소 미러 쿼리 + restated pinned 상태 집합(`_COMPARABLE_RUN_STATUSES = {SUCCEEDED, PARTIALLY_SUCCEEDED}`, `(started_at, id)` DESC - P8-2/P8-4 restatement 선례). orchestration의 private helper(`_latest_comparable_run`)는 import하지 않았다(private helper는 중복이지 import가 아니다 - P4-3 decision 6)하고 application 계층은 읽기 전용(신규 public export 추가 불가 - 스펙 제약). ruling은 API 테스트로 behaviour pin: newer FAILED run 제외 / latest SUCCEEDED 우선(구 pair 행은 표면 자연 이탈) / latest PARTIALLY_SUCCEEDED 비교 가능.

### 4. 응답 필드 명명

트리거 envelope = `relations` + `skips`(서비스 `ComparisonOutcome` rows+skips 미러 - worker discretion 기록). 목록 = P1 `{"items": [...], "count": <int>}` envelope(repositories/evidence 선례). 트리거 응답에 count 중복 필드 없음(ReevaluationResponse가 run 외 중복 count를 싣지 않는 것과 일관).

### 5. LLM 스텁 메커니즘

P7-3 `_patch_llm_factory` 관행 미러: 라우트 모듈의 `OpenAIClient`를 MockTransport 배선 팩토리로 patch(`.invalid` TLD + 합성 API key - P5-1 규율). 게이트 테스트는 `factory_calls == []`로 client 미생성을 pin하고 `handler_calls == []`로 LLM 호출 0을 pin. happy path의 purpose payload는 시드된 grounding id(104/204)를 인용한 유효 PurposeSimilarityResult JSON(score 85 - derivation bar 통과)이라 real pipeline을 통과한다. real endpoint 호출 0.

### 6. fixed 메시지 어휘 (라우트-로컬)

- `_MSG_COMPARISON_SELF_PAIR = "comparison requires two distinct repositories"` (422)
- `_MSG_LLM_DISABLED = "comparison requires llm evaluation to be enabled"` (409 - reevaluation "reevaluation requires ..." 평행)
- `_MSG_LLM_MODEL_UNSET = "comparison requires llm model to be configured"` (409)
- `_MSG_COMPARISON_CONFLICT = "comparison already exists for the selected repositories"` (409 - 서비스 메시지(run id 인용) echo 금지; UI 어휘로 저장소 pair 관용 표현)
- `_MSG_COMPARISON_INCOMPLETE = "comparison did not complete"` (502 - reevaluation "reevaluation did not complete" 평행; semantic/ValueError/IntegrityError 단일 버킷)
- 404 = `_MSG_REPOSITORY_NOT_FOUND`(analysis.py:107 import - 재정의 금지 스펙 준수)

### 7. ValueError -> 502 (대안 미제시)

스펙 기본 매핑 채택: 셀프 페어 프리체크 후 도달하는 서비스 ValueError(same-run 방어 / 완전형 attribution / persistence 방어 = 전부 서버측 이상) + 예상 밖 IntegrityError(좁은 catch)는 단일 502 + logger.error 고정 텍스트(P7-3 선례). 500 등 대안 제시 근거 없음 - 오너 상향 불요(기본 매핑 그대로).

### 8. 기타 기록 결정

- **GET 셀프 페어**: edge 프리체크 없음. 동일 저장소 query는 양측에 같은 run을 해석하나 self pair 행은 존재 불가(트리거 차단) -> 정직한 200 empty가 정답(검증 발명 금지 - 라우트 docstring 기록).
- **409/502 로깅**: 고정 텍스트만. run id는 라우트 수준에서 run 해석 중복 없이는 불가(P3-4 규율은 run id 허용하나 optional); 서비스는 성공 시 summary log(run ids/counts/reason codes)를 자체 기록. semantic 오류 메시지는 LLM 출력 프래그먼트를 반영 가능(schema parsing echo) -> 로그/응답 모두 금지(R-85.7).
- **테스트 픽스처 FK pragma**: comparison family 관행(orchestration/persistence 테스트)을 채택 - API 테스트도 깊은 seeding chain(repository -> run -> fact/evidence -> relation)이라 enforcement가 시드 실수를 잡는다. test_reevaluation_api.py의 bare fixture와의 편차는 의도(기록).
- **main.py 배치**: reevaluation 인접(두 동기 Flow 트리거), include_router 순서는 매칭 무영향(disjoint paths).

## P8-6 Handoff (UI 소비 계약)

### 최종 API 표면

```text
POST /comparisons
  body: {"repository_a_id": "<uuid>", "repository_b_id": "<uuid>"}   (둘 다 필수)
  200 -> {"relations": [ComparisonRelationOut], "skips": [ComparisonSkipOut]}

GET /comparisons?repository_a_id=<uuid>&repository_b_id=<uuid>       (둘 다 필수)
  200 -> {"items": [ComparisonRelationOut], "count": <int>}

ComparisonRelationOut (TypeScript 타입 미러의 원천):
  id: uuid(string)
  source_analysis_run_id: uuid(string)   # canonical 정규화 순서(ruling 1) - 호출 순서 아님
  target_analysis_run_id: uuid(string)
  relation_type: "TECH_STACK_SIMILARITY" | "STRUCTURE_SIMILARITY" | "PURPOSE_SIMILARITY" | "POSSIBLE_DUPLICATE"
  similarity_score: int | null          # null = 미평가(영 zero 금지 - DATA_MODEL :102/:147); sanctioned 경로의 행은 항상 int
  explanation: string                   # 저장 텍스트 verbatim(행 존재 자체가 비교 실행 사실)
  evidence_ids: string[]                # evidence_ids_json 원본(FR-08 per-claim grounding; excerpt/content_hash 없음)
  created_at: string(ISO8601)           # naive-UTC 관행

ComparisonSkipOut:
  relation_type: (위 RelationType 어휘)
  reason: string                        # pinned 코드 verbatim: no_present_facts / no_citable_evidence /
                                        # unparseable_values / no_usable_signals / deferred_judgement
```

목록 순서: `(created_at, id)` 오름차순 passthrough(서비스 결정론). a/b swap -> 동일 행(order-agnostic - 테스트 pin).

### 오류 계약 (UI 오류 표시 어휘)

| status | detail (fixed) | 발생 |
|---|---|---|
| 404 | "repository not found" | 어느 쪽 저장소든 미존재(양 엔드포인트) |
| 422 | "comparison requires two distinct repositories" | 셀프 페어(POST만) |
| 422 | FastAPI 표준 validation | malformed body/query uuid(양 엔드포인트 - opaque path id 규율과 의도적 비대칭) |
| 409 | "comparison requires llm evaluation to be enabled" | llm_enabled=false(POST) |
| 409 | "comparison requires llm model to be configured" | llm_model=""(POST) |
| 409 | "comparison already exists for the selected repositories" | 동일 run pair 재트리거(POST) |
| 502 | "comparison did not complete" | semantic 실패 / 서비스 계약 이상(POST) |

detail은 전부 input echo 금지(run id/저장소 경로/서비스 메시지 미포함) - UI는 위 fixed 어휘로 표시.

### 정직 상태 표면 (완료 조건 4 시각화)

- **skips 페이로드**: 트리거 200 body의 `skips[]` - 보류 차원 시각화. zero rows + non-empty skips = 200(오류 아님): "분석 정보가 부족한 비교는 보류"의 직접 표면.
- **zero-row 의미**: GET empty = 현재 pair에 비교 데이터 없음(비교가능 run 부재 또는 해당 pair 행 아직 없음). 404/409 아님.
- **과거 run 행**: DB에 잔존(삭제 없음, append-only)하나 latest-run 해석 때문에 새 분석 후 구 run pair 기준 행은 GET 표면에서 자연 이탈 - 재트리거는 새 run pair를 비교한다(라우트 docstring 기록). UI는 "현재 비교"만 표시하면 됨.

### 오너 검토 요청 등급 요약

1. **LLM 비활성 결정론적-전용 비교**(제품 결정): 현재는 게이트 409. TECH_STACK/STRUCTURE는 LLM 독립이나 PURPOSE 차원이 스킵됨 - 결정론적-전용 모드는 orchestration 시그니처 변경 필요(스코프 외).
2. **3+ 저장소 비교**(Flow C 확장 - 제품 결정): 현 API는 pair 전용(2개 저장소). N-way는 스키마(pair+type UNIQUE)와 policy(2-input) 모두 재작업 대상.
3. **ValueError->502 코드 선택**: 워커는 스펙 기본 매핑 채택, 대안(예: 500) 제시 근거 없음 - 확정 불요나 기록용.
4. (상속 - P8-4 오너 큐 무변경): 파생 threshold 70, prompt_version 공백, 역순 pair UNIQUE 제한.

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| 기준선 pytest(변경 전) | PASS | 877 passed, 4 skipped - 스펙 기준선과 정확히 일치 |
| `pip install -e ".[dev]"` | SKIP(선례) | pyproject.toml 무수정 - 의존성 변경 0(`git status`로 확인) |
| `ruff check .` | PASS | "All checks passed!" exit 0 |
| `ruff format --check .` | PASS | "158 files already formatted" exit 0 (기대 155+3=158 일치) |
| pytest(전체) | PASS | 897 passed, 4 skipped = 877+20 신규 정확 일치 - 경고 1건은 fastapi/starlette httpx deprecation(서드파티, 무관) |
| 신규 테스트 collect/run | PASS | test_comparison_api.py 20개 collect, 전부 pass |
| ASCII 바이트 스캔(신규 3파일) | PASS | non-ASCII 바이트 0(routes 403줄 / schemas 152줄 / tests 1091줄 순수 ASCII) |
| main.py 비-ASCII | PASS(기존) | U+2014 x2(6바이트)는 HEAD 기재 - `git show HEAD:` 대조로 이번 edit 추가 0 확인 |
| 오염 스캔 | PASS | 아래 오염 스캔 섹션: 4파일 + 보고서 0 range hits + chr() 양성 대조군 6/6 + 픽스처 삭제 확인 |
| 온디스크 검증 | PASS | grep 마커: `def trigger_comparison`(1) / `def list_comparisons`(1) / `class ComparisonTriggerResponse`(1) / `class ComparisonRelationOut`(1) / `_MSG_COMPARISON_INCOMPLETE`(라우트 3+테스트 3) |
| Git 경계성 | PASS | `git status`: main.py 변경(+5줄) + 신규 untracked 3파일뿐; commit/push 미수행 |
| 안전 규칙 | PASS | 저장소 콘텐츠 실행 0, shell=True 0, GitHub write 0, 시크릿 로깅 0(API key private - client 규율), 실 DB 미접근(테스트는 tmp_path sqlite만), LLM 스텁=MockTransport(.invalid TLD)+합성 키 |

## Acceptance criteria

- [x] R-85.1 신규 3파일 + main.py 9번째 라우터; backend 한정; 무접촉 경로 유지 - Files, Git 경계성
- [x] R-85.2 POST /comparisons 동기 실행; body UUID 자동 422; 200 = relations+skips 정직 페이로드; 재트리거 409 passthrough - 라우트 + 테스트 10
- [x] R-85.3 트리거 흐름 순서(settings -> edge 프리체크 422 -> R5 게이트 409 x2 client 생성 전 -> OpenAIClient -> compare -> 직렬화); LLM 비활성 결정론적-전용은 오너 큐 - 라우트 docstring + 테스트 1-3
- [x] R-85.4 오류 매핑 표 전문(404 import 상수 / 422 edge / 409 never-echo / 502 semantic / 502 ValueError+IntegrityError / zero-row 200) - 테스트 4-7, 9
- [x] R-85.5 GET /comparisons: 양쪽 필수 query(자동 422) / 존재 확인 404 / run ruling 미러 / list_comparison_relations envelope / run 부재 200 empty / swap 동일 - 테스트 11-18
- [x] R-85.6 스키마 5종 + RelationTypeLiteral 미러(divergence 0, pin 테스트) / similarity_score null 규율 / excerpt 제외 / live ORM 직렬화(요청 session 범위 내) - schemas + 테스트 19
- [x] R-85.7 로깅: 409/502 고정 텍스트만(run id 불가 기록), 콘텐츠/LLM 출력 금지, 시크릿 로깅 0 - 라우트 logger.error 3개소 전부 고정 문자열
- [x] R-85.8 테스트 매트릭스(게이트 순서 pin / 오류 매핑 + never-echo pin / happy path 전 필드 / zero-row / list 8종 / 어휘 pin / 표면 20) - test_comparison_api.py 20개
- [x] R-85.9 4커맨드 계약(pip skip 선례 / ruff x2 / pytest 897+4); 오염 스캔 0 hits + chr() 양성 대조 + 비Hangul dump; 코드 파일 ASCII-only - Verification/오염 스캔
- [x] R-85.10 P8-6 handoff(API 표면 / 오류 계약 / 정직 상태 표면 / 오너 큐 / 워커 결정 큐) - 위 Handoff 섹션

## Risks and limitations

- 동기 트리거: 긴 비교는 요청을 차단한다(폴링 없음 - R-Y4 규율; MVP 볼륨 가정). UI는 진행 중 상태를 따로 관측할 수 없음(트리거 응답이 완결 결과).
- run 해석 미러 중복: 라우트 미러 쿼리와 orchestration ruling 간 드립트 위험 - restatement 선례대로 도메인 테스트가 집합 드립트를 잡고, API 테스트 3종(FAILED 제외/latest-wins/PARTIALLY)이 행동을 pin. 미래 wave에서 public export가 생기면 수렴 검토.
- `similarity_score` NULL은 sanctioned 경로에서 불가(행은 항상 int score) - 컬럼은 DATA_MODEL :147 nullable 유지. 스키마의 `int | None`은 계약 정직성(미평가 표현 여지).
- 409/502 로그에 run id 부재(라우트 수준 한계) - 서비스 success log가 run ids를 기록하며, 실패 시 run id는 의도적으로 노출하지 않는다(never-echo 규율의 로그측 미러).
- live ORM: `ComparisonOutcome.rows` 속성 접근은 요청 session 범위 내(SessionDep open 보장) - 응답 생성 밖 detach/cache 없음(P8-4 handoff record 준수).
- LLM 비결정성 상속: purpose score/explanation은 호출마다 변할 수 있고 파생 행이 그 변이를 상속한다(P8-4 record 유지).
- GET self-pair query(a==b)는 empty 반환(검증 발명 대신 정직 상태) - UI는 셀프 페어를 트리거 단계에서 이미 차단.

## Remaining work

- P8-6(비교 UI - Flow C 프론트엔드): 위 API 표면의 TypeScript 타입 미러 + relations/skips 렌더링 + 오류 어휘 표시. frontend 무접촉 diff proof는 P8-6 wave.
- 오너 결정 4건(LLM 비활성 전용 모드 / 3+ 저장소 / ValueError 코드 확정 / P8-4 상속 항목).

## Worker decision log

| Decision | Rationale |
|---|---|
| 경로 = /comparisons (POST+GET) | Flow C 어휘; pair 자원 resource-style; reevaluation shape는 저장소 액션이라 별개 |
| 트리거 envelope = relations+skips | ComparisonOutcome rows+skips 미러; count 중복 없음(ReevaluationResponse 일관) |
| relation_type = Literal 미러 + pin / reason = str | P7-1 W-4 관행(vocabulary pin); reason은 verbatim passthrough(코드 발명 금지) |
| run 해석 = 최소 미러 쿼리 + restated 집합 | private import 금지(P4-3 d6) + application 읽기 전용; restatement 선례; behaviour pin 3종 |
| LLM 스텁 = P7-3 factory seam + MockTransport | client 미생성 pin 가능(factory_calls); real pipeline 통과(payload 유효성) |
| ValueError -> 502 기본 매핑 | P7-3 선례; 대안 근거 없음 |
| GET 셀프 페어 프리체크 없음 | self pair 행 존재 불가 -> 정직 200 empty; 검증 발명 금지 |
| 테스트 FK pragma ON | comparison family 관행; 깊은 seeding chain 보호 |
| 409/502 로그 고정 텍스트만 | run id 라우트 수준 불가 + semantic 메시지의 LLM 출력 echo 위험 |
| main.py 배치 = reevaluation 인접 | 동기 Flow 트리거 인접; 순서 무관(disjoint paths) |

## 오염 스캔

- 스캐너: 저장소 외부 스크래치 디렉터리에 둔 python 스캐너(`contamination_scan.py`), `PYTHONIOENCODING=utf-8`(cp949 크래시 교훈).
- 범위: CJK 한자 U+4E00-U+9FFF, 가나 U+3040-U+30FF, Cyrillic U+0400-U+04FF, ZWSP U+200B, Thai U+0E00-U+0E7F, Latin Extended U+1E00-U+1EFF. Hangul(U+AC00-U+D7AF)은 보고서 허용 어휘로 별도 카운트.
- 스캔 대상: 신규 코드 파일 3 + main.py + 이 보고서.
- 결과: 코드 파일 3건 non-ASCII 바이트 0(순수 ASCII 바이트 스캔으로 재확인). main.py는 U+2014(EM DASH) x2 - HEAD 기재로 `git show HEAD:` 코드포인트 대조에서 이번 edit 추가 0 확인(6-range 비오염). 보고서: Hangul+ASCII만 사용, 6-range 0 hit.
- 비Hangul codepoint dump(6-range 사각지대 보충): 전 파일 대상 non-ASCII/non-Hangul codepoint 전수 dump 결과 - 코드 파일 0건, main.py의 U+2014 x2뿐(EM DASH - 6-range 외 확립 기호, 기존 파일 관행).
- 양성 대조군: `chr()`로 구성한 픽스처(U+4E2D / U+30C6 / U+042F / U+200B / U+0E01 / U+1E0D - 리터럴 없이 코드포인트 생성)가 스캐너에 6건 모두 감지됨(exit 1) -> 스캐너 작동 확인. 픽스처 파일은 삭제 후 부재 확인(`ls` 실패).