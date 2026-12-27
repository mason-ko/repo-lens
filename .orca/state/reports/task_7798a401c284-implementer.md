# Phase 6-2: 평가 프로필 기본값 구성 (Evaluation Profile) — Implementer Report

- Task ID: task_7798a401c284
- Dispatch ID: ctx_4f836fc0a872
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

DEVELOPMENT_PLAN Phase 6 작업 6을 구현했다. PRD FR-05 평가 영역 10개를 안정 어휘로 고정하는
도메인 프로필 모듈을 신설하고(`domain/evaluation/profile.py`), 평가 컨텍스트에 `criteria` 섹션을
추가하며(ARCHITECTURE §6 컨텍스트 계약 :207 "평가 기준 및 출력 스키마" 완성), 프롬프트를
`eval-v2`로 bump하고 criterion id 지시를 system prompt에 추가했으며, `validate_evaluation_result`
에 rule-2 어휘 검사를 삽입했다(ARCHITECTURE §6 :220 — R2 후속 선행 조건 fulfilled).

1. **프로필 모듈(신규)** — `CriterionSpec`/`EvaluationProfile` frozen dataclass + `DEFAULT_PROFILE`
   (name "default", PRD 순서 1-10) + `PROFILE_CRITERION_IDS` frozenset + `validate_criterion_id`
   (P6-1 `validate_recommended_category` 패턴 미러, `-> str`). label 10개는 PRD 원문 철자 그대로.
   affinity 매핑은 범위 밖(P6-3 — Coordinator ruling, PRD 근거 없는 매핑 미발명).
2. **컨텍스트 연동** — `build_evaluation_context` 출력에 `criteria` 섹션
   (`[{"id", "label"}, ...]`, DEFAULT_PROFILE 순서). 기존 섹션/상한/정렬 불변.
3. **프롬프트** — `PROMPT_VERSION` `eval-v1` → `eval-v2` (§7 버전 관리; 기존 run의 v1 기록 보존,
   재평가 시 새 AnalysisRun으로 분리). system prompt에 "criterion은 criteria 목록의 id 중 정확히
   하나" 지시 추가(fixed constant 유지 — 프로필 어휘는 저장소 입력 아님, §10 규율 불변). 사용자
   템플릿 예시 `<criterion_name>` → `<criterion_id>`.
4. **rule-2 검증** — `CriterionValidationError`(신규, `EvidenceValidationError` 서브클래스) +
   `_validate_criterion_vocabulary`: strip 후 `PROFILE_CRITERION_IDS` 정확 일치(strict — 대소문자/
   라벨/유사 문자열 불허). 검사 순서는 ARCHITECTURE §6 서버 검증 규칙 순서 미러(rule-2가
   rule-3/4 앞). 위반 시 전체 거부 관행 유지.
5. **테스트** — 신규 `test_evaluation_profile.py` 5건 + `test_evidence_validation.py` rule-2 4건 +
   `test_context_builder.py` criteria 섹션 1건 = **신규 10건**. Phase 5 테스트 갱신(파일별 사유는
   §Files 참조)은 함수 수 불변. 최종 **611 passed + 4 skipped**(기준선 601+4 + 신규 10만 증가),
   ruff check/format 클린, frontend 76/76 실측 불변. commit/push 없음(체크포인트는 Coordinator).

## Files

신규(owned paths):
- `backend/app/domain/evaluation/profile.py`: 프로필 어휘 모듈. 위치 근거는 spec 지정(FACT_CATEGORIES가
  domain/analysis에 어휘 상수로 있는 관례 미러 — 도메인 어휘). docstring에 PRD FR-05 출처 + "프로필
  기본값" 의미(단일 DEFAULT_PROFILE — 설정 파일/Settings 키 없음: MVP 단일 사용자, 필요 근거 부재 —
  AGENTS "infrastructure without a demonstrated need" 금지) + affinity 매핑 범위 밖(P6-3) 기록.
  **행번호 비고**: spec 인용(:104-114/:105-114)은 현재 문서 기준 1 오프셋 — 실제 평가 영역 목록은
  `docs/PRD.md` :103-112(FR-05 헤더 :101). label 10개는 실제 PRD 원문과 철자 대조 완료(정확히 일치),
  docstring/test는 실제 행번호(:103-112)를 인용한다.
- `backend/tests/test_evaluation_profile.py`: 테스트 5건 — ① DEFAULT_PROFILE 10개 id/label 철자 어서션
  (리터럴 EXPECTED_CRITERIA 목록, PRD 순서) ② id 유일성 + PROFILE_CRITERION_IDS frozenset 등가 ③
  validator 10종 통과(반환값==입력) ④ 비회원 ValueError(한글 라벨 2종/대소문자 변형 2종/오타/공백/빈
  문자열/구 free-form "code_quality") ⑤ frozen 불변성(FrozenInstanceError — CriterionSpec·
  EvaluationProfile attribute mutation). 순수 모듈 테스트(DB/LLM 없음). P6-1 validator 테스트 스타일
  (loop + pytest.raises) 미러.

수정(app):
- `backend/app/application/evaluation/context.py`: `_criteria_section()` helper + 출력 dict에 `"criteria"`
  키(`"analysis"` 다음, `"facts_summary"` 앞 — worker decision 5) + Returns docstring + module
  docstring에 P6-2 추가 노트. 기존 섹션/상한/정렬 불변.
- `backend/app/application/evaluation/prompts.py`: `PROMPT_VERSION` `"eval-v2"`(bump 사유 주석) +
  system prompt criterion id 지시 + 사용자 템플릿 `<criterion_id>` + module docstring P6-2 노트
  (§10 규율 불변 명시).
- `backend/app/application/evaluation/validation.py`: `CriterionValidationError` +
  `_validate_criterion_vocabulary` + `validate_evaluation_result` 루프 삽입(worker decision 1-2) +
  module docstring scope note 갱신(rule-2 fulfilled, rule-5는 P6-3 범위 유지) + `__all__` 갱신.

수정(Phase 5 테스트 — 갱신 사유):
- `backend/tests/test_context_builder.py`: ① top-level shape 집합에 `"criteria"`(섹션 추가의 직접
  결과 — 기존 5키 존재 불변 어서션 유지) ② `test_prompt_version` eval-v2(템플릿 변경 bump — spec
  금지 목록 아님, §7 관리) ③ 신규 criteria 섹션 테스트 1건(순서/내용/row shape — 리터럴 철자는
  test_evaluation_profile가 pin, 여기는 wiring 검증) ④ docstring 커버리지 목록 갱신.
- `backend/tests/test_evaluation_execution.py`: ① `test_prompt_version_constant` eval-v2 ②
  payload/`_criterion` 헬퍼·assertion의 `"code_quality"` → `"technical_depth"`(실제
  execute_evaluation → validate_evaluation_result 경유 — 미교체 시 실패) ③ `"test_coverage"` →
  `"testing_verification"`, `"dependencies"`(criterion 용) → `"implementation_completeness"`
  (free-form 샘플 → 프로필 id — spec axis 4 지시, grep 전수 확인).
- `backend/tests/test_evaluation_orchestration.py`: payload/assertion `"code_quality"` →
  `"technical_depth"`(실제 execute_evaluation 경유). **`"old_criterion"` 보존**(worker decision 4 —
  어휘 강제 이전 시대의 legacy 행: 직접 insert, 검증 미경유, append-only 테스트의 의미 그 자체).
- `backend/tests/test_evidence_validation.py`: ① `_criterion` 헬퍼 기본값 `"code_quality"` →
  `"technical_depth"`(validate_evaluation_result 경유 테스트 실패 방지) ② docstring scope 확장
  (rule-2 커버리지 — 검증 로직이 같은 파일에 있으므로 같은 테스트 파일에 테스트) ③ 신규 rule-2
  테스트 4건(§Summary 5 참조 — fixtures 재사용, 기존 관행 미러).
- `backend/tests/test_evaluation_persistence.py`: `"code_quality"` → `"technical_depth"`(LLM 출력
  샘플 정합 — helper·persist 테스트·model_construct guard 테스트 4곳). **정렬 픽스처 문자열 보존**
  (`"late item"`/`"early item"`/`"tie low id"`/`"tie high id"`/`"other run"` — worker decision 4:
  직접 insert 행, criterion 미언급, (created_at, id) 정렬 의미의 리터럴).
- `backend/tests/test_output_schema.py`: `"code_quality"` → `"technical_depth"`(스키마 레벨 샘플
  정합 — 스키마 자체는 무접촉: 어휘 강제는 app-layer, spec axis 3).

무접촉: `docs/`(DEVELOPMENT.md §12 서술, PROJECT_CONTEXT §7.6/§7.7, DATA_MODEL — spec 금지 목록),
`backend/app/application/evaluation/schemas.py`(스펙 axis 목록 외 — worker decision 9), frontend,
`domain/evaluation/__init__.py`·`application/evaluation/__init__.py`(worker decision 7),
`execution.py`(서브클래스 설계로 수정 불요 — worker decision 1).

## Verification

`backend/`에서 실행, 전부 exit 0:

| Command/check | Result | Evidence |
|---|---|---|
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS | exit 0 |
| `.venv/Scripts/ruff.exe check .` | PASS | "All checks passed!" |
| `.venv/Scripts/ruff.exe format --check .` | PASS | "112 files already formatted"(신규 2 files의 trailing newline + 호출 1건 폴딩은 `ruff format`으로 소거 후 재확인) |
| `.venv/Scripts/python.exe -m pytest` | PASS | **611 passed, 4 skipped**, 25.33s(기준선 601+4 + 신규 10; 갱신 테스트 수 불변) |
| baseline 확인(변경 전 pytest) | PASS | 601 passed, 4 skipped — 기준선 실측 확인 후 착수 |
| frontend `npm test` (무접촉 실측) | PASS | 76/76 passed (vitest, 6 files) |
| diff 한정성 | PASS | `git status --porcelain`: backend 산출 11 경로만(수정 9 + 신규 2), frontend/docs 무접촉 |

신규 테스트 10건 내역: test_evaluation_profile 5(위 Files ①-⑤) + test_evidence_validation rule-2 4
(10종 프로필 id 전체 통과 / 미등록 거부 — 한글 라벨·대소문자 변형·구 free-form·오타 / strip 허용
(공백 감싼 유효 id 통과) / 다중 evaluations 중 1건 위반 시 전체 거부) + test_context_builder 1
(criteria 섹션 DEFAULT_PROFILE 순서·내용·row shape).

중간 실패 1건(수정 완료): `test_unregistered_criterion_rejected`의 거부 케이스 4번째가 의도는 오타
였으나 실제로는 등록 유효 id("technical_depth")와 동일 문자열이어서 DID NOT RAISE — pytest가 적발,
진짜 오타 변형("technical_dept", 마지막 h 탈락)으로 교체 후 전건 통과. 최종 실행이 위 표의 611+4다.

## Worker decisions

1. **검증 오류 타입** — `CriterionValidationError(EvidenceValidationError)` 서브클래스 신규 정의.
   근거: ① validation.py 관행(검사 카테고리별 전용 예외 + f-string 메시지) 미러 ② `execution.py`는
   스펙 axis 목록 외(무수정)인데 Phase 5 래핑 계약(`except EvidenceValidationError` →
   EvaluationExecutionError)을 보존해야 하므로("PROMPT_VERSION bump 외 Phase 5 동작 변경 없음")
   서브클래스가 최소 선택 ③ 호출자가 카테고리 구분이 필요하면 서브클래스 catch 가능. 메시지 패턴은
   validation.py의 간결 스타일 미러(어휘 전체 열거 없음 — 도메인 validator는 열거하는 것과 대조적,
   레이어별 스타일 차이로 기록): `f"criterion {value!r} is not a registered evaluation criterion"`
   (받은 값 그대로 인용 — 공백 포함 원본 표시).
2. **검사 위치** — `validate_evaluation_result` 루프 안에서 item별 criterion 검사를 Evidence 참조
   검사 앞에 배치. 근거: ARCHITECTURE §6 서버 검증 규칙 열거 순서(rule-2 :220가 rule-3/4 :221-222
   앞) 미러 + criterion은 item의 identity(선행 검증이 자연스러움). 기존 schema(EvaluationResult
   Pydantic) → 검증 흐름 유지, 전체 거부 관행 유지(1건 위반 → 전체 거부, 기존 Evidence 테스트와
   동일 관행 — 신규 테스트로 명시).
3. **strip 의미** — rule-2는 `criterion.strip()` 후 정확 일치(spec axis 3 "strip 후" 문자 그대로 —
   LLM 공백 노이즈 허용). 도메인 `validate_criterion_id`는 strip 없음(엄격 정확 일치 — P6-1
   `validate_recommended_category` 미러; spec axis 4의 "공백" 비회원 케이스가 여기서 ValueError).
   두 레이어의 의도적 허용도 차이로 주석/이 보고서에 기록. 둘 다 테스트로 pin(도메인: `" technical_depth "`
   → ValueError / rule-2: `" technical_depth "` → 통과).
4. **기존 테스트 갱신 폭** — LLM 출력 샘플을 모델링하는 값만 프로필 id로 교체(grep 전수 확인:
   "code_quality" 5개 파일, "test_coverage" 1, criterion 용 "dependencies" 1 — 모두 교체). 직접
   insert하는 DB 픽스처 문자열은 보존: `"old_criterion"`(legacy 이력 행 — 어휘 강제 이전-era 행이
   그대로 보존됨을 보이는 append-only 테스트의 의미), `"late item"`/`"tie low id"`류(정렬/격리
   픽스키 — criterion 미언급, 검증 미경유). 누락 시 pytest 실패로 적발되는 구조이며, 최종 스위트는
   green이다.
5. **criteria 섹션 위치** — 출력 dict에서 `"analysis"` 다음, `"facts_summary"` 앞(주제 메타데이터 →
   평가 어휘 → 근거 데이터 → limits 메타). JSON 직렬화 순서는 insertion order이므로 결정적. 기존
   섹션 내부/상한/정렬 불변.
6. **frozen dataclass 형태** — `@dataclass(frozen=True, slots=True)`(고정 어휘 dataclass 선례
   `ManifestDefinition` 미러 — infrastructure analyzers). 불변성 테스트는 attribute mutation →
   FrozenInstanceError(AttributeError 서브클래스).
7. **`__init__.py` 무수정** — `domain/evaluation/__init__.py`·`application/evaluation/__init__.py`
   모두 손대지 않음: 스펙 axis 1-4의 파일 목록이 명시적이고, 신규 소비부(context.py/validation.py/
   테스트)는 저장소 관행대로 구체 모듈 경로 import(`app.domain.evaluation.profile`). 재수출이
   원하면 Coordinator 승인 하 1줄 follow-up.
8. **`validate_criterion_id` 반환 `-> str`** — spec 명시 시그니처 + P6-1 worker decision 1 선례
   (검증된 값 반환; None 반환 패턴과 상호 호환).
9. **schemas.py field description 보존** — `EvaluationCriterion.criterion` description의 예시
   `'code_quality'`는 이제 유효하지 않은 어휘이나 schemas.py는 스펙 axis 목록 외(무접촉). 잔여
   작업으로 기록(P6-7 문서화 또는 후속 1줄 수정 권장).
10. **rule-2 테스트 위치** — `test_evidence_validation.py`에 배치 — spec의 "mirror validation test
    file conventions" 지시를 충실히 따른다(같은 validation.py의 테스트 파일, fixture 재사용,
    in-memory row 관행).
    test_evaluation_profile.py는 프로필 모듈 테스트(스펙 axis 4 항목 1-4)에 한정.

## Acceptance criteria

- [x] axis 1 — 프로필 모듈: 10개 criterion_id/label(PRD 철자 그대로)·순서 1-10·frozen dataclass·
      PROFILE_CRITERION_IDS·validate_criterion_id(-> str, ValueError fast-fail) — 테스트 ①-⑤
- [x] axis 1 — affinity 매핑 미포함(P6-3 예약), docstring에 프로필 기본값 의미 + 위치 근거 기록
- [x] axis 2 — context `criteria` 섹션(DEFAULT_PROFILE 순서, 기존 섹션/상한/정렬 불변) — 신규
      테스트 + top-level shape 갱신
- [x] axis 2 — PROMPT_VERSION eval-v2 + system prompt id 지시(fixed constant 유지) + 템플릿
      `<criterion_id>` — test_context_builder/test_evaluation_execution version 어서션
- [x] axis 3 — rule-2 검증: strip 후 정확 일치(strict), 기존 검증 흐름 내 삽입, 전체 거부 관행 —
      신규 테스트 4건
- [x] axis 3 — rule-5는 범위 밖(P6-3)으로 docstring scope note에 기록
- [x] axis 4 — 신규 테스트 10건 + Phase 5 갱신(파일별 사유 §Files) + 갱신 함수 수 불변(601→611은
      신규 10분)
- [x] 커맨드 계약 4건 exit 0, 기준선 유지(601+4 → 611+4) — §Verification
- [x] frontend 무접촉 76/76 실측 — §Verification
- [x] 문서 파일 무수정(DEVELOPMENT.md/PROJECT_CONTEXT.md/DATA_MODEL.md — git status 확인),
      label 임의 변경/재번역 없음, PROMPT_VERSION bump 외 Phase 5 동작 변경 없음
- [x] 저장소 코드 실행 없음, shell=True 없음, GitHub 쓰기 없음, 시크릿 로깅 없음, 무관 파일 변경 없음

## Risks and limitations

- **공백 감싼 criterion의 persist 형상**: rule-2는 strip 후 통과시키지만 저장 경로는 원본(공백 포함)을
  기록한다 — 정규화(strip)는 후속 작업 후보(범위 밖). 도메인 validator는 엄격하므로 저장 경로의
  fast-fail 적용 시에는 정규화 선행 필요.
- **래핑 메시지 prefix**: `execute_evaluation`는 CriterionValidationError를 기존
  `"Evidence validation failed: ..."` prefix로 래핑한다(서브클래스 설계의 의도된 결과 — execution.py
  무수정으로 Phase 5 계약 보존). prefix가 의미상 부정확하나 체이닝(`__cause__`)은 정확하다;
  refinement는 후속(task 범위 외).
- **schemas.py description 예시 노후화**('code_quality' — worker decision 9): 스키마 검증 동작에는
  영향 없음(어휘 강제는 app-layer), JSON schema 메타데이터의 예시 문자열만 표시는 outdated.
- **rule-5 부재(계속)**: 인용 Evidence의 주장 관련성 최소 규칙은 미검증(P6-3) — DEVELOPMENT.md
  :1010-1015의 "rule-2 부재" 서술도 이제 부분 stale(P6-7 문서화 태스크 갱신 대상, spec 금지 목록).
- **affinity 매핑 미정의(P6-3)**: criterion ↔ fact category 관련성이 설계되지 않아 rule-5 구현 시
  결정해야 한다 — 본 태스크는 PRD 근거 없는 매핑을 발명하지 않았다(Coordinator ruling).
- **v1 기록 보존**: 기존 AnalysisRun 행의 prompt_version "eval-v1"은 카탈로그성 free text 컬럼이라
  마이그레이션 불요(보존이 목표 — §7). 재평가는 새 run + eval-v2로 분리된다.
- **FK PRAGMA 공백 등 계승 한도**: 본 태스크는 스키마를 변경하지 않으므로 P3-1부터 기록된 한도를
  상속받는다(해당 없음에 가까움 — 무상태 어휘 모듈).

## Remaining work

- 없음(본 태스크 범위 내). 후속: P6-3(rule-5 관련성 + affinity 매핑 판단), P6-7 문서화
  (DEVELOPMENT.md §12 eval-v1/free-form criterion 서술 :851/:866/:1010-1015 갱신 + schemas.py
  description 예시 수정 권장), PROJECT_CONTEXT §7.7 체크포인트에 bump/어휘 결정 기록(Coordinator).
- 제품오너 승인 필요 결정 사항: 신규 없음(모든 결정이 spec/PRD 기반; worker decision 1-10은 명시적
  보고 대상이나 승인 블로커 아님).