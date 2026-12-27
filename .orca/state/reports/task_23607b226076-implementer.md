# Phase 8-2: 결정론적 비교 정책 (작업 1-3) — Implementer Report

- Task ID: task_23607b226076
- Dispatch ID: ctx_a369eb7c0683
- Report outcome: SUCCEEDED
- Date: 2026-12-28

## Summary

P8-1 산출물(`RELATION_TYPES` 4값 + `RepositoryRelation`) 위에 Phase 8 작업 1-3(기술 스택/의존성/구조적
특징 비교)의 **결정론적 순수 정책**을 구현했다. `application/comparison/policy.py`의 `compare_runs`는
두 run의 persisted `RepositoryFact` + `Evidence` 행에 대한 순수 함수다 — LLM 호출 0, DB 접근 0, 영속화
0, 로깅 0(import grep 증명, §Verification). P6-3 recommendation policy 선례 미러(결정론적 순수 함수
on 도메인 행 — ARCHITECTURE §5 불필요한 LLM 호출 회피).

1. **Dimension 2종** — `TECH_STACK_SIMILARITY`(작업 1+2: `languages.*` / `dependencies.*` PRESENT
   fact-key 집합 Jaccard 하위 신호 평균 + 패키지명 정규화 추출) / `STRUCTURE_SIMILARITY`(작업 3:
   `structure.symlinks` paths Jaccard + `structure.directories` count min/max 비율). 점수 =
   `round(100 x mean)` 정확 half-up 정수(Fraction 유리수 연산 — worker decision 1), 0-100 fast-fail.
2. **스킵 사유 코드 4종** — `no_present_facts` / `no_citable_evidence` / `unparseable_values` /
   `no_usable_signals`(spec 3종 pin + 1종 확장). 스킵 = 행 미기록(보류 = 정직한 상태 — 완료 조건 4;
   NULL/스킵은 0이 아님 — P7-6 규율). 결과 구조 `(results, skips)`.
3. **Evidence 인용 (FR-08)** — dimension category 매핑 x 양 run, VALID만 인용, run/repository 귀속
   검증(handoff (4) — `issue_evidence` 일관성 가드 선례), run당 상한 20 + 우선순위 ruling(coverage
   grounding 우선 → 최신순 → id asc). 근거 0 → dimension 스킵.
4. **정직 공개** — truncated 플래그 explanation 공개(하한값 고지), unparseable/malformed 값 스킵 +
   공개(analysis.py:204 선례 계승 — 침묵 무시 0), 귀속 거부 건수 공개.
5. **테스트 45건**(34 함수, parametrized 2) — R-82.4 매트릭스 전체. 전체 스위트 **787 passed + 4
   skipped**(기준선 742+4 정밀 유지, 신규 45만 증가). backend 커맨드 계약 4종 exit 0. frontend/
   domain/api/docs/migration 무접촉(git status 신규 3파일 한정). commit/push 없음.

## Files

신규(owned paths — spec 변경 허용 목록과 일치):

- `backend/app/application/comparison/policy.py`(953행): 순수 비교 정책. module docstring에 purity
  계약 + ruling 4건(R-82.2 공통/차원1/차원2/R-82.3) + worker decision 8건 전체 기록. 상수: fact-key
  어휘 재선언(evidence_issuance/context.py 재선언 선례 — services import는 session/logging 오염),
  dimension category 매핑, 스킵 코드 4, `_CITATION_CAP_PER_RUN = 20`, coverage prefix, PEP 503/508
  정규화 패턴. struct 3(`SubSignalReport` / `ComparisonDimensionResult` / `ComparisonSkip` — frozen +
  slots, P6-2 관행) + 함수 19 + 공개 entry `compare_runs`.
- `backend/app/application/comparison/__init__.py`(31행): 패키지 export(공개 entry 1 + struct 3 +
  스킵 코드 4) — recommendation 패키지 레이아웃 미러.
- `backend/tests/test_comparison_policy.py`(907행): 테스트 34 함수/45 item — §Verification 표 참조.
  P6-3 테스트 관행 미러(in-memory 도메인 인스턴스, fixed UUID, parametrized pin).

수정: 없음(tracked 파일 변경 0 — `git diff --stat` 공백). 무접촉 증명: `git status --porcelain -uall`
= 신규 3파일만; frontend/domain/api/docs/마이그레이션 diff 0파일.

## Dimension 알고리즘 구현 요약 (ruling 상수 실제 값)

**공통 신호 규칙**(R-82.2): 집합 구성원 = PRESENT fact만(ABSENT = 확실한 부재 — 스택 구성 아님,
UNKNOWN = 불확실 — 결측은 부정 사실이 아님). `truncated` 플래그는 비율 계산에 영향 없음(집합 구성은
이진)하되 explanation에 공개(하한값 정직 고지). `value_json` 파싱 실패(invalid JSON 또는 non-dict
파싱) = unusable — 집합 제외 + explanation 공개. 점수 = `round(100 x ratio)` 정수, 0-100 위반 시
ValueError fast-fail(클램핑 금지 — handoff (3); 구조상 도달 불가라 defensive). 근거 신호 없음 →
점수 없음(스킵) — 스킵 차원은 result 객체 자체가 없다.

**Dimension 1 — TECH_STACK_SIMILARITY**: 하위 신호 A = `languages.*` PRESENT fact-key 집합 Jaccard
(shared/union, 언어명은 prefix 제거). 하위 신호 B = `dependencies.*` PRESENT fact-key 집합 Jaccard +
패키지명 추출(worker decision 5: list형 키 = PEP 508 leading run + PEP 503 collapse; dict형 npm
섹션 = 키 lowercase; `optional_dependencies` 포함 — analyzer `total_count`가 카운트하므로). dimension
점수 = 사용 가능 하위 신호 평균 x 100 half-up; 한 신호만 가능하면 단독; 둘 다 불가 → 스킵. 가중치
(files/code_bytes) 발명 거부 ruling 계승 — MVP는 집합 중복만, 값(공유 언어 수, 공유/차이 패키지 수)은
explanation에 보고.

**Dimension 2 — STRUCTURE_SIMILARITY**: 하위 신호 A = `structure.symlinks` paths 집합 Jaccard(양쪽
모두 paths 비어있지 않을 때만 — 빈 집합은 신호 아님). 하위 신호 B = `structure.directories` count
비율 min/max(양측 count > 0일 때만). explanation: 공유 symlink 수 + 양측 paths 수, 디렉터리 카운트
양측 값 + empty 카운트 + 비율, truncated 공개.

**반올림 ruling(worker decision 1 — 실측 근거)**: `_score_from_ratios` = `floor(100 x mean + 1/2)`를
`fractions.Fraction` 정확 유리수 연산으로. Python `round()`는 banker's(`round(12.5) == 12` — 기각),
binary float는 경계를 뒤집음(실측: `100 * (23/40)` = 57.49999999999999... → float half-up 57, 정확
57.5의 half-up은 58). 테스트가 12.5→13(public API), 23/40→58, 37.5→38, 1/3→33, 0, 100, mean 5/12→42
을 pin. display 소수(`:.2f`)는 informational — 점수는 float 미사용.

**상수 표**(ruling 상수 전부 — 오너 검토 요청 등급):

| 상수 | 값 | 근거 |
|---|---|---|
| `_CITATION_CAP_PER_RUN` | 20 | spec 예시값 + 실측 자연 행수(§Evidence 인용 ruling) |
| 스킵 코드 | `no_present_facts` / `no_citable_evidence` / `unparseable_values` / `no_usable_signals` | spec 3종 + 1종 확장(worker decision 2) — verbatim export |
| 하위 신호 이름 | `languages` / `dependencies` / `symlinks` / `directories` | spec 하위 신호 라벨(worker decision 7) |
| dimension category 매핑 | TECH = {languages, dependencies}, STRUCTURE = {structure} | spec R-82.3 인용 후보 |
| coverage prefix | `coverage grounding:` | evidence_issuance `_issue_coverage_grounding` observation 템플릿(:656-658) — Phase 4-2 테스트 pin |
| availability 임계 | paths 비어있지 않음(양측), count > 0(양측) | spec R-82.2 명시 + worker decision 3 확장(languages/dependencies: usable PRESENT >= 1) |
| 점수 범위 | 0-100 int, 위반 ValueError | handoff (3) — 클램핑 금지 |

## 스킵 사유 코드 표 (검사 순서 = worker decision 2)

| 순서 | 코드 | 발화 조건 |
|---|---|---|
| 1 | `no_present_facts` | dimension category의 PRESENT fact가 양 run 합쳐 0개 |
| 2 | `no_citable_evidence` | 인용 가능 Evidence 행 0(양 run — VALID + 귀속 검증 후) |
| 3 | `unparseable_values` | PRESENT fact >= 1개 존재했으나 usable 0개(파싱/형상 실패) |
| 4 | `no_usable_signals` | usable fact 존재하나 하위 신호 0개 사용 가능(한쪽 빈 집합/카운트 0) |

스킵 shape = `relation_type` + `reason`(spec 고정 shape). 스킵은 오류가 아니다 — 행 미기록 = 보류.
per-fact 세부(어떤 fact가 unusable인지)는 dimension이 result를 produced할 때 explanation에 공개; 스킵
시 reason code가 정직한 요약이다(shape 상한 — P8-4 오케스트레이션이 로깅 소유).

## Evidence 인용 ruling (R-82.3 — 실측 근거)

- **상한 = 20/run.** 실측 자연 행수(evidence_issuance 매핑 기준): TECH_STACK = languages aggregate
  1행/언어(fact당 1 — 언어 수 상한 없으나 자연 소수) + dependencies coverage-grounding 1행;
  STRUCTURE = GITHUB_METADATA 1행(category "structure" — issuance worker decision 1) + aggregate 2
  행 + symlink FILE 샘플 <= 20(`FILE_SAMPLE_LIMIT` = 20, evidence_issuance.py:157) → worst case 23.
  상한은 STRUCTURE worst case와 병리적 언어 수에서만 작동.
- **우선순위(상한 초과 시)**: coverage-grounding 행 우선(observation prefix 식별 — template drift 시
  우선순위만 silently 하락, Phase 4-2 테스트가 prefix를 pin — limitation 기록) → `collected_at` 내림차
  순(최신순; None = 최소 datetime = 가장 오래됨) → `id` asc(결정론적 tie-break). `datetime.max -
  collected_at` 반전 키로 asc 정렬 내림차순 표현.
- **필터 순서**(기록): category 후보 → run 귀속(anchor 없음 또는 run_id 불일치 = 거부 — 이쪽 run에
  소속됐음을 증명할 수 없음) → repository 정합(귀속된 행들이 복수 repository_id 가리키면 Side 전체
  거부 — 귀속 불신; DATA_MODEL :85 / `issue_evidence` 가드 선례 evidence_persistence.py:93-99) →
  VALID만 인용(STALE/UNAVAILABLE = policy filter — anomaly 아님, 거부 카운트 안함) → 우선순위 정렬 →
  cap.
- **거부 공개**: run attribution / repository inconsistency 건수는 > 0일 때만 explanation 거부 조항에
  포함("Rejected: N run attribution, M repository inconsistency.").
- ** 인용 0 → dimension 스킵**(`no_citable_evidence`) — 근거 없는 주장은 FR-08 위반.
- `evidence_ids` = 인용 행 id의 sorted str tuple(P5-4/P6-3 sorted-union 선례).

## 입력 구성 관행 (P6-3 미러 실측)

spec "도메인 모델 인스턴스 또는 plain data — P6-3 테스트 관행 실측 후 결정" 항목: `test_recommendation_policy.py`
실측 결과 `_row()` 헬퍼가 **in-memory 도메인 인스턴스**(session 없음, fixed `_RUN_ID = uuid.UUID(int=1)`,
필드 명시 입력)를 구성 — 동일 관행 미러: `RepositoryFact`(`value_json` = `json.dumps` 텍스트 — persisted
form) + `Evidence`(id/validity_status/collected_at 명시 — SQLAlchemy 컬럼 default는 flush 시 적용되므로
in-memory에서는 None; policy는 persisted form 전제). 프라이빗 helper import 관행도 실측 확인
(`test_context_builder.py:32` `_CI_PROVIDER_BY_EXACT_PATH`, `test_decision_api.py:53-54` `_MSG_*`) —
방어 분기 테스트(`_score_from_ratios`)에 사용.

## Verification

`backend/`에서 실행, 전부 exit 0:

| Command/check | Result | Evidence |
|---|---|---|
| `pip install -e ".[dev]"` | PASS | exit 0 — editable install 유지(venv 의존성 무변경) |
| `ruff check .` | PASS | exit 0 — "All checks passed!"(신규 3파일: I001/RUF022/ISC004는 `ruff format` + `--fix`로 소거 — isort constants-first 순서) |
| `ruff format --check .` | PASS | exit 0 — "145 files already formatted"(기준선 142 + 신규 3) |
| `pytest`(전체) | PASS | exit 0 — **787 passed, 4 skipped**(기준선 742+4 + 신규 45 정밀 일치), 29.44s |
| 기준선 사전 실측(변경 전) | PASS | 742 passed + 4 skipped, 28.13s — P8-1 보고서 수치와 정밀 일치 |
| 신규 테스트 collect | PASS | 45 tests collected(34 함수; parametrized: rounding 7 + shapes 6) |
| 순수성 import grep | PASS | policy.py import = stdlib 9(json/re/collections.abc/dataclasses/datetime/fractions/math/typing/uuid) + 도메인 모델 3(analysis/comparison/evidence — 타입 어노테이션용, P6-3 크로스도메인 선례). 금지 패턴(llm/session/engine/logging/logger/persisten/settings/httpx/requests/subprocess/os.system/open(/socket/urllib) 매칭 = **전부 docstring/주석 본문**, 코드 사용 0 |
| diff 한정성 | PASS | `git status --porcelain -uall`: 신규 3파일만; `git diff --stat` 공백(tracked 변경 0); frontend/domain/api/docs/migration 0파일 |
| 오염 스캔 | PASS | python codepoint 스캐너(6 range — CJK 4e00-9fff, 가나 3040-30ff, 키릴 0400-04ff, ZWSP 200b, 태국어 0e00-0e7f, LatinExtB 1e00-1eff — Hangul 제외): 변경파일 3건 **0 hit**; 본 보고서 재스캔 결과 = §오염 스캔 절 기록 |
| 양성 대조 | PASS | chr() 픽스처(range당 문자 1개: U+4E2D/U+30C6/U+042F/U+200B/U+0E01/U+1E0D — literal 미사용, P8-1 함정 회피) temp 디렉터리 구성 → 스캔 **6 hit**(전 range 적출) → 픽스처 삭제 확인(`fixture removed: True`) |

신규 테스트 45건(R-82.4 목록 전체 + 관행 미러): ① dimension 점수 산술 pin(identical 100, mean 25/42,
단독 신호 50, min/max 대칭 60) ② half-up 경계(12.5→13 public API, 23/40→58, 37.5→38, 1/3→33, 0, 100,
mean 5/12→42) + banker's/float 대조 pin(`round(12.5)==12`, float path 57) ③ 범위 fast-fail(ValueError
주입 — out of range 2건 + empty guard) ④ PRESENT-only 집합 규칙(ABSENT/UNKNOWN/NOT_APPLICABLE 제외 —
score 100 pin으로 증명) ⑤ 스킵 4종 verbatim + 행 미기록 partition(results+skips = dimension 2, skipped
차원에 result 객체 없음) ⑥ NULL≠0( zero-overlap result score 0 존재 vs 스킵은 result 부재) ⑦ truncated
공개 pin(비율 불영향 + "lower bounds" 문구) ⑧ unparseable 부분 공개 + 제외, 형상 6종 pin(invalid JSON/
string/array/null/number/truncated object) ⑨ tier-2 형상 거부(symlinks paths non-list → unusable 공개)
⑩ evidence run 귀속 거부(타 run 행 제외 + 거부 조항) ⑪ repository 정합 거부(Side 전체) ⑫ VALID 필터
(STALE 제외 + 거부 조항 없음 — filter ruling) ⑬ cap 20/run ⑭ 우선순위(coverage 우선 + oldest
non-coverage 탈락 + 총 21) ⑮ evidence_ids sorted str ⑯ 결정론성( fresh 인스턴스 등가) ⑰ frozen shape
(FrozenInstanceError 3종) ⑱ 생성 유형 2종만(PURPOSE/POSSIBLE 배제 pin) ⑲ 패키지 정규화(PEP 503 vs npm
vs fallback vs optional) ⑳ multi-run side fast-fail(메시지 quoting) ㉑ empty input = 정직한 스킵
(ValueError 아님 — R-P6 대조).

## Acceptance criteria

- [x] `application/comparison/` 순수 정책 — LLM/DB/영속화/로깅 0(import grep 증명 — §Verification
  순수성 행; 금지 패턴 매칭 전부 docstring 본문)
- [x] Dimension 2종(TECH_STACK: 언어+의존성 하위 신호 평균 / STRUCTURE: symlink+디렉터리 프로필) —
  PRESENT-only 집합, round 0-100 fast-fail, NULL≠0 — 테스트 ①②④⑤⑥
- [x] 스킵 4종 + 사유 코드 verbatim(행 미기록 = 보류 — 완료 조건 4) — 테스트 ⑤, 코드 상수 export
- [x] Evidence 인용: category 매핑 + VALID 필터 + run/repository 귀속 검증 + 상한 ruling 실측 근거 +
  근거 0 → 스킵 — 테스트 ⑩⑪⑫⑬⑭, §Evidence 인용 ruling
- [x] truncated/unparseable 정직 공개(침묵 무시 0) — 테스트 ⑦⑧⑨
- [x] 테스트 전부 green — 787 passed + 4 skipped(742+4+45 정밀 일치), backend 커맨드 계약 4종 exit 0
- [x] frontend/domain/api/docs/migration 무접촉 diff 증명(git status 신규 3파일 한정, git diff 공백)
- [x] 오염 스캔 0 hit + 양성 대조(chr() 픽스처 6 hit — 삭제 확인)
- [x] ruling 상수 전부 보고서 기록(오너 검토 요청 등급 — §상수 표) + P8-4 handoff 노트(§Remaining work)

## Risks and limitations

- **coverage-grounding 식별 = observation prefix 의존**("coverage grounding:" — pinned issuance
  템플릿, Phase 4-2 테스트가 pin). template drift 시 인용 우선순위만 silently 하락(오류 아님). 구조화
  마커(fact_key/fact id 링크)는 DATA_MODEL 공백(Evidence에 fact_key 없음 — issuance worker decision 2
 와 동일 공백)이라 본 wave에서 불가; smallest choice로 prefix 채택 + 기록.
- **패키지명 추출은 best-effort**: unknown/malformed shape은 패키지 0 기여 + 무공개(fact-key Jaccard
  신호는 무영향). 정규화 차이 내재 — list형 PEP 503 collapse(`zope.interface` → `zope-interface`) vs
  npm dict lowercase(`@org/widget` 유지): 크로스 ecosystem 토큰 불일치는 본질(다른 ecosystem은 fact-key
  신호도 다름). non-str 리스트 항목은 skip(무공개 — analyzer가 리스트를 정제하므로 부식 경로 밖).
- **repository 정합 검증 = side 내 일관성**(복수 repository_id → side 전체 거부). 완전한 run↔repository
  정합(`AnalysisRun.repository_id` == evidence.repository_id — DATA_MODEL :85 완전형)은 AnalysisRun 행이
  필요 — 입력 계약(fact+evidence 행) 밖. P8-4 오케스트레이션(run 행 보유) 사전 검사 후보로 handoff.
- **자기 쌍 가드 부재(의도 — handoff (2))**: `source == target` 거부는 P8-4/P8-5 소유. 같은 run을 양쪽
 으로 호출하면 정책은 퇴화 자기비교(100)를 계산한다 — 가드는 오케스트레이션 규율.
- **쌍 정규화 부재(의도 — handoff (1))**: P8-4 프리체크가 UUID 문자열 순서 canonical 정렬 소유(P8-1
  ruling 1). 본 정책은 입력 순서에 의존하지 않는다(집합 연산 — A/B 대칭)하지만, 저장 키 정규화는 별개.
- **explanation 데이터 토큰**: 템플릿은 ASCII 영문이고 언어명/fact key/패키지명/symlink 경로는 데이터
  그대로 통과(사실 변환 없음 — 정직 공개). 실제 스캐너 출력은 ASCII(확장자 매핑 언어명, repo-relative
  경로)이나 비-ASCII 저장소 콘텐츠는 verbatim 도달 가능.
- **FK PRAGMA 등 계승 한도**: 본 wave는 순수 모듈(무접촉) — P3-1/P4-1 한도 기록은 변경 없음.
- **스킵 shape 상한**: `relation_type` + `reason`만(spec 고정) — per-fact unusable 세부 details는
  result 존재 시에만 explanation에 공개. 스킵 시 세부 내용은 reason code가 요약(P8-4 로깅 후보).

## Remaining work

**P8-4 handoff 노트(저장/프리체크가 소비할 계약)**:

- **결과 struct 스키마**(저장 경계 — `RepositoryRelation` 컬럼 매핑):
  - `ComparisonDimensionResult(relation_type: str, score: int, explanation: str,
    evidence_ids: tuple[str, ...], sub_signals: tuple[SubSignalReport, ...])` —
    `relation_type` → `relation_type`(검증됨 — `validate_relation_type`), `score` →
    `similarity_score`(int 0-100; 스킵 차원은 행 미기록이므로 저장 시 NOT NULL 상당),
    `explanation` → `explanation`(Text NOT NULL — non-empty 보장: 템플릿 고정),
    `evidence_ids` → `evidence_ids_json`(list(str) 변환 — FR-08 연결), `created_at`은 영속화 계층
    (`utc_now_naive`).
  - `SubSignalReport(name: str, ratio: float, shared_members: tuple[str, ...])` — name은 pinned
    어휘 4종, ratio는 informational float(점수는 정확 연산), shared_members는 정렬 tuple.
- **스킵 사유 코드**(package `__init__`에서 export — verbatim 소비): `SKIP_NO_PRESENT_FACTS` /
  `SKIP_NO_CITABLE_EVIDENCE` / `SKIP_UNPARSEABLE_VALUES` / `SKIP_NO_USABLE_SIGNALS`. 스킵 = 행
  미기록(보류) — 완료 조건 4. 로깅/오케스트레이션은 P8-4 소유(본 정책 로깅 0).
- **신호 재사용 지점**(POSSIBLE_DUPLICATE 파생 — FR-08 :147): `dependencies` sub_signal의
  `shared_members` = 정규화 공유 패키지명(P8-4 파생 규칙의 구조화 입력 — 언어/프레임워크 동일만으로
  판정 금지 ruling은 P8-4 소유). `languages` shared_members(공유 언어명), `symlinks` shared_members
  (공유 경로)도 동일 shape.
- **P8-4 프리체크 후보**(P8-1 handoff 계승): (1) 쌍 정규화(UUID 문자열 순서 canonical), (2) 자기 쌍
  ValueError, (3) 저장소 수준 중복 사전 검사(ruling 3), (4) evidence ID 동일 저장소·동일 run 귀속
  검증 완전형(AnalysisRun 행 보유 시), (6) pair+type IntegrityError 사전 검사(ruling 2 — run id 인용
  명확 오류).
- 후속 wave: P8-3 LLM 의미론적 유사성(`PURPOSE_SIMILARITY` — 본 wave 미생성), P8-5 Comparison API,
  P8-6 Comparison UI(작업 7 — 8번째 화면), P8-7 문서(§15), P8-8 QA 게이트.
- 제품오너 승인 필요 결정 사항: 없음(모든 상수/형식이 spec ruling 기반 — ruling 표 §Dimension 알고리즘
  요약; worker decision 표는 objection 시 조정 가능 — AGENTS.md 규칙 7).

## Worker decisions

1-8행은 `policy.py` 모듈 docstring의 번호 결정 기록과 일대일 대응(docstring은 "full rationale in the
P8-2 implementer report"라고 명시). 9-12행은 보고서 보조 결정 — 근거는 본 보고서의 §입력 구성 관행 /
§Evidence 인용 ruling / §Risks 및 표의 근거 열에 있다.

| # | 결정 | 근거 |
|---|---|---|
| 1 | **반올림 = Fraction 정확 연산 + half-up**(`floor(100x mean + 1/2)`) — Python `round()`(banker's)와 float 경로 기각 | 실측: `round(12.5)==12`(banker's), `100*(23/40)` float = 57.499... → 57 vs 정확 57.5 → 58. 경계 결정론 + reviewer 직관(12.5→13). **오너 검토 요청 등급** |
| 2 | 스킵 코드 어휘 4종 + 검사 순서(1 facts → 2 evidence → 3 parse → 4 signals) | spec 3종 pin + `no_usable_signals` 확장("등 — 워커가 실측 기준으로 확장"). 순서 = spec 열거 순서 계승; 부분 unparseable + signal 불가 → 4번(세부 공개는 result 시 explanation) |
| 3 | 하위 신호 가용성 = 양측 비어있지 않음(languages/dependencies: usable PRESENT >= 1; symlinks: paths 비어있음; directories: count > 0) | 한쪽 빈 집합의 Jaccard 0 = "결측을 부정 사실로" 위조(AGENTS.md 결측≠부재 + spec symlink "빈 집합은 신호 아님".rule의 일반화) |
| 4 | Tier-2 형상 규율(symlinks paths list-of-str; directories count/empty_count int — bool 거부); malformed → unusable + 공개 | spec 파싱 실패 rule의 형상 확장 — "침묵 무시 금지"(malformed dict를 빈 집합으로 재해석하는 것은 silent transformation) |
| 5 | 패키지 추출 type-driven(list = PEP 508 leading run + PEP 503 collapse; dict = npm lowercase; optional_dependencies 포함; unknown → 0 패키지 무공개) | manifests.py `_aggregate`/`_apply_listing_cap` 실측 shape. npm scope(`@org/x`)는 PEP 503 collapse가 훼손 → dict는 lowercase만. optional 포함 근거: analyzer `total_count`가 groups를 카운트 |
| 6 | empty input = 정직한 스킵(ValueError 아님) + multi-run side만 fast-fail | R-P6 대조 명시: 비교의 스킵 규율은 정보 부족을 1급 정직한 상태로 만듦(완료 조건 4). one-side-one-run 계약 위반만 fast-fail(메시지 quoting — rule-2) |
| 7 | 하위 신호 이름 어휘 4종(spec 라벨) + `SubSignalReport.ratio` float + `shared_members` 재사용 신호 | spec "필드 설계는 워커 결정" 항목 — storage 경계 4필드 + 재사용 신호 최소 shape. ratio float은 consumer 편의(점수는 정확) |
| 8 | explanation 템플릿 = 결정론적 English ASCII(P6-3 선례) + 데이터 토큰 verbatim | 템플릿 ASCII pin; 사실(언어명/경로/패키지명) 변환 없음 — 정직 공개. 거부 조항은 > 0일 때만(noise 최소화) |
| 9 | 입력 = 도메인 인스턴스(`RepositoryFact`/`Evidence`, persisted shape) — spec "P6-3 관행 실측 후 결정" 항목 | 실측: `test_recommendation_policy.py` `_row()` = in-memory 도메인 인스턴스(session 없음, fixed UUID) — 동일 미러. value_json = JSON 텍스트(persisted form — 파싱 rule이 meaningful해지는 형태) |
| 10 | `compare_runs(facts_a, facts_b, evidence_a, evidence_b)` — side별 4분할 시그니처 | 쌍 본질(pair-shaped) + run 귀속 검증 직관(side별 anchor) + `RepositoryRelation(source, target)` 대칭. run anchor는 fact에서 파생(입력 계약 = 행만) |
| 11 | repository 정합 = side 내 일관성(복수 → side 전체 거부) | fact에 repository_id 없음(공백) — 검증 가능한 최소 형태. 완전형(run↔repo)은 P8-4 handoff(§Risks) |
| 12 | cap 20/run(spec 예시) + 우선순위 coverage → 최신순 → id asc | 실측 자연 행수 표(§Evidence 인용 ruling) — cap은 STRUCTURE worst case(23)에서만 작동. coverage 식별 = pinned prefix(recorded limitation) |

## 오염 스캔 재스캔 (본 보고서 포함)

본 보고서 작성 직후 6-range python 스캐너(§Verification과 동일 파이프라인 — CJK/가나/키릴/ZWSP/태국어/
LatinExtB, Hangul 제외)로 첫 스캔을 실행했다:

- 변경파일 3건(`policy.py` / `__init__.py` / `test_comparison_policy.py`): **0 hit**(첫 패스부터 clean).
- 보고서 본문: **34 hit**(CJK 23 + 가나 1 + 태국어 10) — 초안 작성 시 의도치 않게 유입된 literal 문자
  (P8-1 보고서 오염 사고와 동일 패턴). 전수 한글/영문 대체어로 교체한 후 재스캔 = **0 hit**.
- chr() 양성 대조: range당 문자 1개(U+4E2D/U+30C6/U+042F/U+200B/U+0E01/U+1E0D — literal 미사용)
  픽스처 구성 → 스캔 **6 hit**(전 range 적출) → 픽스처 삭제 확인(`fixture removed: True`).

교체 후에도 본문 어디에도 literal 비-ASCII 문자(한자/가나/키릴/태국어/베트남어/ZWSP)가 없다 — 모든
코드포인트 지칭은 U+ 표기로만 했다(P8-1 오염 사고 교훈).

참고: 1차 교체 이후 Worker decisions 주석 작성 시에도 literal 문자 1건이 재유입되었고, 최종 스캔
이전에 자체 검토로 적출·교체했다 — 위 "재스캔 0 hit" 기록은 그 교체 이후 실행한 최종 스캔 결과다.
이 near-miss가 보고서 작성 후 스캔 파이프라인 재실행이 필수인 이유의 실증이다(P8-1 교훈 재확인).