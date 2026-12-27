# Phase 7-2: API evaluation/recommendation/improvement-spec 엔드포인트 — Implementer Report

- Task ID: task_774eecf37e89
- Dispatch ID: ctx_cd90c5385f87
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

Coordinator ruling R-E1~R-E4 그대로 Evaluation Review 표면을 노출했다. 서비스 계층은 전부 기존 것
(list_evaluations run 스코프 / get_recommendation 0..1 / generate_improvement_spec_markdown 순수 함수)
이고 이 wave는 노출만 한다. `backend/app/api/routes/evaluation.py` 신규 + `schemas/evaluation.py`
신규 + `main.py` registration(W-7 패턴: import 줄 확장 + include_router 1줄, analysis 뒤)로 엔드포인트
3종을 제공한다 — `GET /analysis-runs/{run_id}/evaluations`(서비스 `(created_at, id)` 순서 passthrough,
`{"items","count"}` envelope, score None=보류 verbatim), `GET /analysis-runs/{run_id}/recommendation`
(**200 envelope `{"recommendation": RecommendationOut | null}`** — 추천 부재는 오류가 아니라 상태,
404 아님; run 404는 존재 확인용), `POST /analysis-runs/{run_id}/improvement-spec`(조립 → 순수 생성기
호출 → `{"markdown": <str>}`; run 404 외 거부 전부 **409 + 단일 fixed message** "improvement spec
cannot be generated for this run", 내부 메시지 미반영). **generate_recommendation는 이 wave 경로에서
호출하지 않는다**(순수 생성만 — 멱등 side effect를 문서 생성 경로에 발명 금지, R-E2). 라우터 모듈 상단에
P7-4 frontend 이관 대상 contract 전문을 한국어 본문 + 영문 식별자로 고정했다(R-E2 — 본문은 아래
"Contract docstring" 절). 신규 테스트 16건(과제 8영역 전부 커버) 포함 전체 pytest **709 passed +
4 skipped**(기준선 693+4 + 신규 16만 증가), 명령 계약 4종 전부 exit 0. frontend 무접촉(git status
확인 — 76/76 불변 전제). 기존 라우터 4종(health/repositories/evidence/analysis)/도메인/services/
마이그레이션 무수정(analysis.py는 `_MSG_RUN_NOT_FOUND` 상수 읽기만).

### 워커 결정 기록 (AGENTS.md 규칙 7 — smallest reasonable choices, objection 시 조정 가능)

| 결정 | 선택 | 근거 |
|---|---|---|
| **W-1 `_MSG_RUN_NOT_FOUND` 재사용** | no-contact analysis 라우터의 `_MSG_RUN_NOT_FOUND`를 **import**(재사용) | task R-E2가 "analysis.py 상수 재사용 가능"으로 명시 — 읽기 전용(analysis.py 무수정). duplication(evidence.py/analysis.py 각자 로컬 정의 선례)도 허용됐으나 Coordinator의 명시적 재사용허용이 우선. objection 시 W-2선례(duplication)로 전환 가능 |
| **W-2 `_parse_uuid`/`_get_run` 중복** | analysis 라우터의 private helper 2종을 **수정본으로 복제**(import 아님) | W-1/W-2 선례(P4-3 결정 6 — no-contact 모듈의 private helper는 import 대신 중복). analysis.py는 이 wave의 no-contact 경로이므로 helper는 중복, 상수만 재사용(W-1) — task가 상수 재사용을 명시하고 helper는 침묵(=선례 적용) |
| **W-3 confidence Literal mirror 2종 분리** | `EvaluationConfidenceLiteral`(EVALUATION_CONFIDENCE_LABELS) + `RecommendationConfidenceLiteral`(RECOMMENDATION_CONFIDENCE_LABELS)을 **별도** schemas 모듈에 두고 각각 drift-pin | task "confidence 2종 상수" = domain의 confidence 상수 2개(evaluation + recommendation)로 해석. 값이 동일(HIGH/MEDIUM/LOW)해도 분리 유지 — `domain/recommendation/models.py`가 도메인 자치(교차 import 금지)로 독립 상수를 유지하는 design이라 API 계약도 그 분리를 존중. category 6종(RECOMMENDED_CATEGORIES) mirror도 포함 |
| **W-4 `criterion`는 plain `str`** | criterion을 Literal로 고정하지 않음 | ruling이 Literal mirror를 category + confidence로 한정. criterion vocabulary(PROFILE_CRITERION_IDS)는 app-layer enforced이며 이 wave의 API Literal 범위 밖 — 과잉 고정 금지 |
| **W-5 wire 필드명 `_json` 접미사 없음** | `evidence_ids`/`limitations`/`missing_information`(DB 컬럼명 `*_json` 아님) | ruling R-E3이 wire 이름을 명시(EvaluationOut/RecommendationOut 필드 목록). EvidenceOut의 `locator_json`(DB 컬럼 미러)과 다름 — 여기선 Coordinator가 wire contract 이름을 고정했으므로 그대로 미러 |
| **W-6 repository 결손 → 409** | spec 조립 중 repository row 결손(FK로는 도달 불가)이면 동일한 409 fixed message | ruling의 열거 거부 사유(recommendation 없음/IMPROVE 아님/evaluations 비음/target 없음)에는 없으나 "이 run에는 생성 불가"에 매핑 — 단일 fixed message 철학 유지. SQLite FK 미강제 한계(P5-5 기록)상 방어적으로 처리. 기록만 |
| **W-7 `from None`** | 생성기 ValueError → 409 시 `raise ... from None` | 내부 메시지(예 "limited to IMPROVE")가 예외 체인/로그에 절대 새지 않게 — "내부 메시지 미반영" 철학 |
| **W-8 main.py diff 형태** | import 줄 확장(`analysis, evaluation, evidence, ...` 알파벳순) + registration 1줄(analysis 뒤) | task R-E1 "analysis 뒤 — W-7 패턴". 라우터 tag는 모듈명 관행(`tags=["evaluation"]` — evidence/repositories/health 미러) |
| **W-9 404 family 테스트 통합** | unknown + malformed를 엔드포인트당 1테스트로 통합 | task가 "run 404 family"로 표현 + 기대 신규 ~12-16건 — P7-1은 분리였으나 여기선 통합해 건수 범위에 맞춤(양 케이스 동일 opaque 메시지 어서션 유지) |
| **W-10 seed 순서 parent-first** | recommendation 테스트를 run 먼저 seed하도록 수정(자기 검토 중) | P4-1/P7-1 선례(부모→자식). 자식(recommendation)을 부모(run)보다 먼저 seed하면 FK 미강장에 의존 — 견고성을 위해 순서 교정 |

## Files

- `backend/app/api/routes/evaluation.py`: **신규** — 라우터 3엔드포인트(ruling R-E2), contract-pinned docstring(한국어 본문 + 영문 식별자), `_parse_uuid`/`_get_run`/`_evaluation_to_out`/`_recommendation_to_out` private helper, `_MSG_SPEC_NOT_GENERATABLE` 상수(신규 409 메시지), `_MSG_RUN_NOT_FOUND` 재사용(W-1 import), `SessionDep` alias 관행. 라우터 prefix 없음, tags=["evaluation"].
- `backend/app/api/schemas/evaluation.py`: **신규** — `EvaluationOut`(9필드 — grade 제외 R4), `RecommendationOut`(9필드), `EvaluationListResponse`/`RecommendationResponse`/`ImprovementSpecResponse` envelope, Literal mirror 3종(RecommendedCategoryLiteral 6종 + confidence 2종 분리 W-3) + 직렬화 결정 문서화.
- `backend/app/main.py`: **수정(2줄)** — import 줄에 `evaluation` 추가 + `app.include_router(evaluation.router)` 1줄(analysis 뒤, W-8).
- `backend/tests/test_evaluation_api.py`: **신규** — 테스트 16건(과제 8영역 + drift pin, Verification 참조).
- `.orca/state/reports/task_774eecf37e89-implementer.md`: 본 보고서.
- **무변경(읽기 전용 확인):** `app/api/routes/{health,repositories,evidence,analysis}.py`(analysis는 `_MSG_RUN_NOT_FOUND` 읽기만), `app/domain/**`, `backend/alembic/**`, `app/application/services/**`(P3~P6 전체), `app/application/recommendation/**`(순수 함수 호출만), `frontend/**`, 설계 문서, `pyproject.toml` — git status/diff 대조.

## Verification

모든 명령 cwd `backend/`, 인터프리터 `.venv/Scripts/python.exe`(Python 3.13 — PATH의 기본 python은 3.11이라 프로젝트 venv 사용; venv는 `pip install -e ".[dev]"`로 editable 확인). 명령 계약 #1-4 전부 exit 0:

| Command/check | Result | Evidence |
|---|---|---|
| 기준선 사전 확인 (변경 후 모듈 wired, 신규 테스트 전) | PASS | `pytest` = **693 passed, 4 skipped** — 스펙 기준선과 정확히 일치(신규 모듈이 main.py로 import돼도 기존 테스트 무손상) |
| #1 `pip install -e ".[dev]"` | PASS | exit 0 |
| #2 `ruff check .` | PASS | "All checks passed!" exit 0 — 저장소 전체 |
| #3 `ruff format --check .` | PASS | "129 files already formatted" exit 0 (기준선 126 + 신규 3파일) |
| #4 `pytest` (최종) | PASS | **709 passed, 4 skipped** = 기준선 693+4 + 신규 16만 증가 (warning은 P0-6/§7.2 기록 StarletteDeprecationWarning — 무관) |
| 신규 파일 단위 pytest | PASS | `tests/test_evaluation_api.py` = 16 passed (seed 순서 교정 전후 2회) |
| frontend 무접촉 | PASS | `git status --short frontend/` 출력 없음 — frontend 테스트 미실행(무접촉, 커맨드 계약은 backend 한정; 76/76 불변 전제) |
| git status 소유 범위 | PASS | 내 변경분만: `M backend/app/main.py`(2줄), `?? backend/app/api/routes/evaluation.py`, `?? backend/app/api/schemas/evaluation.py`, `?? backend/tests/test_evaluation_api.py` + 본 보고서 |
| main.py diff 형태 | PASS | `git diff` = import 줄 1줄 확장(알파벳순) + include_router 1줄(analysis 뒤) — W-7/W-8 패턴 그대로 |
| 외부 문자 오염 스캔 | PASS | 신규 3파일 non-ASCII = Hangul(한국어 본문) + EM DASH(U+2014)뿐; CJK ideograph/CJK 구두점/fullwidth 문자 **0**(스캔으로 확인 — P7-1이 발견했던 중국문자 유입 없음). 화살표는 ASCII `->` 사용 |
| score None 0 치환 없음 (availability 규율) | PASS | `test_list_evaluations_score_null_passthrough` — score=None→null verbatim, score=0→0 verbatim(둘이 혼동되지 않음), missing_information None→null(R3) |
| 추천 부재 = 200 null (404 아님) | PASS | `test_get_recommendation_absent_returns_null` — run 존재 + 추천 부재 → 200 `{"recommendation": null}` |
| opaque 404 (존재 노출 금지) | PASS | evaluations/recommendation/spec 전 경로 unknown·malformed id가 동일 fixed message 404(`_MSG_RUN_NOT_FOUND` — analysis 상수 재사용) — 422 아님 |
| 409 단일 fixed message (내부 메시지 미반영) | PASS | 거부 4사유(recommendation 없음/KEEP/evaluations 비음/target 없음) 전부 409 + 동일 메시지; 내부 fragment("limited to IMPROVE"/"requires at least one evaluation row"/"no improvement targets"/함수명) 응답 text 부재 어서션 |
| side-effect 부재 | PASS | `test_post_improvement_spec_no_side_effects` — spec POST 후 recommendation count=1(신규 row 없음), evaluation id 집합 불변, row 내용(summary) 불변 — 읽기+순수 생성만 |
| 시크릿/저장소 코드 실행 없음 | PASS | 이 wave의 코드는 로컬 DB 읽기 + 순수 문자열 생성만 — git/subprocess/네트워크/GitHub/LLM 호출 경로 없음, `shell=True` 없음. 테스트는 tmp_path SQLite + 합성 settings(실 .env 토큰 차단) |

### 신규 테스트 16건 목록 (과제 8영역 매핑)

- **영역 1 (evaluations 목록):** `test_list_evaluations_scoped_and_ordered`(run 스코프 + 서비스 `(created_at, id)` 순서 passthrough — out-of-order insert로 id tie-break pin, 다른 run 미포함) / `test_list_evaluations_empty_shape` / `test_list_evaluations_score_null_passthrough`(score None→null, 0→0, missing None→null, reasoning verbatim)
- **영역 2 (evaluations run 404):** `test_list_evaluations_run_404_family`(unknown + malformed 동일 opaque)
- **영역 3 (recommendation):** `test_get_recommendation_full_fields`(존재 시 200 envelope 전체 9필드) / `test_get_recommendation_absent_returns_null`(부재 시 200 + null — 404 아님) / `test_get_recommendation_run_404_family`
- **영역 4 (improvement-spec happy):** `test_post_improvement_spec_happy_path`(IMPROVE fixture → 200 `{"markdown": ...}` + FR-11 6개 절 heading 존재 + 생성 경고 문구 포함 + header full_name)
- **영역 5 (improvement-spec 거부 409 family):** `test_post_improvement_spec_no_recommendation_returns_409` / `test_post_improvement_spec_not_improve_returns_409`(KEEP) / `test_post_improvement_spec_empty_evaluations_returns_409`(run+recommendation만) / `test_post_improvement_spec_no_targets_returns_409`(전부 score>=60) — 전부 단일 fixed message + 내부 메시지 미반영 어서션
- **영역 6 (improvement-spec run 404):** `test_post_improvement_spec_run_404_family`
- **영역 7 (contract shape 회귀) + drift pin:** `test_contract_key_sets_pinned`(EvaluationOut 9필드/RecommendationOut 9필드/envelope 3종 key 집합 고정 — P7-4 이관 대비) / `test_schema_literals_mirror_domain_constants`(Literal 3종 ↔ domain constants)
- **영역 8 (side-effect 부재):** `test_post_improvement_spec_no_side_effects`

## Contract docstring (P7-4 이관 대상 전문 — `backend/app/api/routes/evaluation.py` 모듈 docstring의 wire contract 블록)

```text
GET /analysis-runs/{run_id}/evaluations
200 -> {"items": [EvaluationOut], "count": <int>}
EvaluationOut: id(string/uuid, opaque), criterion(string),
  score(int|null — None=보류, 0 치환 금지),
  confidence_label("HIGH"|"MEDIUM"|"LOW"), reasoning(string),
  evidence_ids(list[string]), limitations(list[string]),
  missing_information(list[string]|null), created_at(string ISO8601)
- 순서: 서비스 passthrough — list_evaluations의 (created_at, id)
  오름차순 그대로 (정렬 재발명 금지; 화면의 criterion 그룹핑은
  P7-6 클라이언트 책임).
- 빈 목록: {"items": [], "count": 0} (P1/P7-1 envelope shape 동일).
- unknown 또는 malformed run_id -> 404
  {"detail": "analysis run not found"} (analysis.py 상수 재사용).

GET /analysis-runs/{run_id}/recommendation
200 -> {"recommendation": RecommendationOut | null}
RecommendationOut: id(string/uuid, opaque), analysis_run_id(string/uuid,
  opaque), recommended_category("PIN_CANDIDATE"|"KEEP"|"IMPROVE"|
  "ARCHIVE_CANDIDATE"|"DELETE_CANDIDATE"|"NEEDS_REVIEW"),
  summary(string), rationale(string),
  overall_confidence("HIGH"|"MEDIUM"|"LOW"),
  evidence_ids(list[string]), limitations(list[string]),
  created_at(string ISO8601)
- 추천 부재는 오류가 아니라 상태: 200 + {"recommendation": null}
  (get_recommendation 0..1; availability 철학 미러 — "결측은 부정
  사실 아님"). 404 아님.
- unknown 또는 malformed run_id -> 404 (run 존재 확인용 — 추천의
  유무와 무관하게 동일; 위와 동일한 opaque message).

POST /analysis-runs/{run_id}/improvement-spec
200 -> {"markdown": <str>}
- 조립: run -> repository (FK full_name) + recommendation
  (get_recommendation) + evaluations (list_evaluations) ->
  generate_improvement_spec_markdown (순수 함수; 파일 쓰기 없음 —
  Flow D 복사 경계는 Phase 7 UI).
- 생성 경고 문구(Flow D 경계)는 생성기 출법에 포함 — 그대로 전달.
- 거부 (recommendation 없음 / IMPROVE 아님 / evaluations 비어있음 /
  target 없음 = 생성기 ValueError 계열 전부):
  409 {"detail": "improvement spec cannot be generated for this run"}
  (단일 fixed message — 내부 메시지 미반영; 원인은 recommendation
  엔드포인트로 진단).
- unknown 또는 malformed run_id -> 404 (위와 동일한 opaque message —
  run 존재 확인).
```

P7-4 frontend 클라이언트 참고: 인증 없음(MVP local-first — R-E4/R-A5), 에러는 FastAPI 표준 `{"detail": <string>}`(404 run / 409 spec — fixed plain string, code vocabulary 없음), 목록 envelope은 `{"items", "count"}`, recommendation envelope은 `{"recommendation": ... | null}`, spec envelope은 `{"markdown": ...}`.

## Acceptance criteria

- [x] 라우터 3종 (R-E1/R-E2) — `routes/evaluation.py` + registration 1줄(analysis 뒤); 엔드포인트/경로/순서 passthrough/스코프/409 거부 전부 ruling대로 (테스트 16건으로 증명)
- [x] 추천 부재 = 정직한 null (R-E2) — 200 + `{"recommendation": null}`, 404 아님 (availability 철학 미러)
- [x] spec 생성 = 순수 (R-E2) — generate_recommendation 미호출, 파일 쓰기 없음; side-effect 부재 테스트로 증명
- [x] 409 단일 fixed message (R-E2) — 거부 4사유 전부 동일 메시지, 내부 메시지 미반영 (테스트로 증명)
- [x] opaque 404 (존재 노출 금지) — unknown·malformed 동일 fixed message, 전 경로 (analysis 상수 재사용)
- [x] contract-pinned docstring (R-E2) — 라우터 모듈 상단, 한국어 본문 + 영문 식별자; 보고서에도 전문 수록 (위)
- [x] score None 0 치환 없음 + reasoning 노출 (R-E3) — passthrough 테스트 + review surface 근거
- [x] Literal mirror + drift pin (W-4 관행) — category 6종 + confidence 2종(W-3 분리), domain constants 대조 테스트
- [x] 테스트 8종 (과제 8영역) — 16개 테스트 함수로 전 영역 커버 (위 목록 매핑)
- [x] 커맨드 계약 exit 0 — pip install / ruff check / ruff format --check / pytest 전부 PASS; 최종 **709 passed + 4 skipped** (기준선 693+4 + 신규만 증가)
- [x] frontend 무접촉 (76/76 불변) — git status frontend/ 비어 있음
- [x] 금지 사항 — generate_recommendation side effect 없음, reasoning spec 인용 없음(생성기 규율 불변), score None 0 치환 없음, 기존 라우터 4종/도메인/services/마이그레이션 무수정, 시크릿 로깅 없음, shell=True 없음, 저장소 코드 실행 없음, GitHub 쓰기 없음

## Risks and limitations

1. **`_MSG_RUN_NOT_FOUND` 재사용 vs 중복 (W-1):** analysis 라우터의 private 상수를 import했다. task가 "재사용 가능"으로 명시했고 읽기 전용(analysis.py 무수정)이지만, private symbol 간 결합이다. evidence.py/analysis.py가 각자 로컬 정의한 선례(duplication)와 다름 — objection 시 W-2선례(duplication + 문자 그대로)로 전환 가능. 문자열이 동일하므로 drift 위험은 낮다(테스트가 메시지 상수로 대조).
2. **confidence Literal 2종 분리 해석 (W-3):** task "confidence 2종 상수"를 domain의 confidence 상수 2개(evaluation + recommendation)로 해석하고 각각 mirror했다. 값이 동일(HIGH/MEDIUM/LOW)해도 도메인 자치로 분리를 유지 — 만약 Coordinator가 "단일 RECOMMENDATION_CONFIDENCE_LABELS mirror"를 의도했다면 EvaluationConfidenceLiteral은 제거 대상(objection 시 조정).
3. **repository 결손 409 (W-6):** spec 조립 중 repository row 결손은 FK로는 도달 불가하나 SQLite FK 미강제 한계상 방어적으로 409 처리했다. ruling의 열거 거부 사유엔 없으나 "생성 불가"에 매핑 — 단일 fixed message 철학 유지. 실발생 확률 매우 낮음(기록만).
4. **Literal mirror의 DB 무제약 공존 (W-3):** domain constants 외 값이 DB에 직접 삽입되면(도구/수동) 해당 응답이 500(pydantic validation)이 된다. generous schema 결정(no CHECK)과 API 계약 고정의 짝 behavior — app-layer validator(save 경로)가 정상 경로를 지킨다(P7-1 W-4와 동일 한계).
5. **페이지네이션 없음:** evaluations 목록은 페이지네이션 없이 전체 반환(MVP — 재평가 볼륨 작음, 근거 없는 인프라 금지 AGENTS). run 볼륨이 큰 저장소에서 응답이 커질 수 있음 — 근거 생기면 후속 wave(P7-6 화면)에서 결정.
6. **실데이터 미검증:** 이 wave는 합성 seed(row 직접 삽입)로만 검증 — 실제 analysis 실행이 생성한 evaluations/recommendation에 대한 E2E는 Phase 7 프론트엔드 연결(P7-4~) 또는 QA 게이트에서 실제 데이터로 확인 가능.

## Remaining work

- **P7-3 (후속 wave):** decision 엔드포인트(record/current/history) + 재평가 트리거 + settings — 이 task 범위 밖(명시적). recommendation 산출 orchestration 트리거(P7-3)도 이 wave 경로 밖.
- **P7-4~ (frontend):** 이 contract의 클라이언트 이식 + Evaluation Review/추천 근거/spec 복사 화면 — contract 전문은 위 docstring 절과 `routes/evaluation.py` 모듈 docstring에 고정됨. criterion 그룹핑/P6-6 클라이언트 책임(P7-6).
- **QA 게이트:** Coordinator 판단 (Phase 7 wave 관행).
- git commit/push는 하지 않았다 (Coordinator 수행 범위 — AGENTS git rules).