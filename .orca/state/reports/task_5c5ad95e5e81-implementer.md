# Phase 6-3: 추천 분류 정책 (Recommendation Classification Policy) — Implementer Report

- Task ID: task_5c5ad95e5e81
- Dispatch ID: ctx_f9b278852db8
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

DEVELOPMENT_PLAN Phase 6 작업 1-3(`:160-162`)을 구현했다. 평가 row 위의 **결정적 정책 엔진**
(R-P1 — 추가 LLM 호출 없음)으로 추천 분류를 산출하는 신규 app-layer 패키지
`application/recommendation/`을 신설하고, 완료 조건 :169(모든 추천에 rationale 및 근거)·:170
(정보 부족 시 NEEDS_REVIEW)을 정책 수준에서 충족했다.

1. **순수 정책 모듈(신규)** — `policy.py`: `derive_recommendation(evaluations) ->
   RecommendationDraft`. DB 접근 없음, LLM 호출 없음, Settings 없음(R-P2). 입력은 P5-5 영속
   형상 `Evaluation` row(`confidence_label` 대문자, `missing_information_json` None→빈 리스트,
   `grade` 무시, `reasoning`은 입력만 받고 템플릿에 재인용하지 않음).
2. **NEEDS_REVIEW gate 3종(R-P3, 순서대로 하나면 충분)** — ① pending_ratio >= 1/3 ② 점수 상충
   (>= 80 2건 + <= 40 2건) ③ overall_confidence LOW(R-P4 산출). gate 통과 후 tier: mean >= 80
   PIN_CANDIDATE / >= 60 KEEP / >= 40 IMPROVE / < 40 ARCHIVE_CANDIDATE. **DELETE_CANDIDATE는
   단일-run 정책에서 unreachable**(ruling — 보수적 정책; docstring에 FR-06 "복수의 강한 근거"
   근거 기록, 산출 코드 경로 없음).
3. **overall_confidence 산정(R-P4 — FR-07)** — 신호 4종 가중 합산: 근거의 양(unique evidence
   >= 10 → +1, < 3 → -1), 정보 완결성(pending 0 + missing 0 → +1, ratio >= 1/3 또는 missing
   보유 row >= n/2 → -1), 라벨 일관성(LOW 0건 → +1, LOW 비율 >= 1/3 → -1), 점수 일관성
   (상충 → -1). 합 >= +2 HIGH / <= -1 LOW / 그 외 MEDIUM. LLM이 스스로 출력한 라벨은 신호 1개로만
   반영(유일 근거 아님 — :139 충족). FR-07 "출처 품질" 신호는 MVP 범위 밖(§7.7 후속 후보로
   기록).
4. **산출물 조립(R-P5)** — 결정적 영어 템플릿(ASCII). `evidence_ids`/`limitations`는 전 row
   합집합 sorted(set)(P5-4 선례). summary 한 줄(예: `"KEEP derived from mean score 70.0 over
   3 scored criteria (1 deferred); overall confidence MEDIUM."` / NEEDS_REVIEW는 `"NEEDS_REVIEW:
   <gate reason>"`). rationale 다중 행: (a) 발화 gate+값, (b) tier 계산(mean/scored/pending/
   임계값), (c) 항목별 점수 목록(DEFAULT_PROFILE 순서), (d) confidence 신호 분해+합산,
   (e) DELETE_CANDIDATE unreachable 규정(조건부 포함 — worker decision 1). 도메인 validator
   (`validate_recommended_category`/`validate_recommendation_confidence`) fast-fail 적용,
   summary/rationale strip 비어있지 않음 방어 검사.
5. **R-P6 precondition** — 빈 입력 `ValueError("derive_recommendation requires at least one
   evaluation row")`(P5-4 empty-evidence 선례). P6-4가 grounding 없는 run을 정직 skip하므로
   정책까지 도달하지 않는다.
6. **테스트** — 신규 `test_recommendation_policy.py` 14함수(parametrize 포함 **22건**): 스펙
   매트릭스 12항목 전부 + R3(None missing) 방어 1건(worker decision 6). 최종 **633 passed +
   4 skipped**(기준선 611+4 + 신규 22만 증가), ruff check/format 클린, frontend 76/76 실측
   불변. commit/push 없음(체크포인트는 Coordinator).

## Files

신규(owned paths — `git status`에 이 2경로만 존재, 무관 파일 변경 없음):
- `backend/app/application/recommendation/policy.py`: 순수 정책 모듈. module docstring에
  ruling 전체(R-P1~R-P7) + DELETE_CANDIDATE unreachable 결정(FR-06 "복수의 강한 근거"는 단일
  평가로 성립 불가 — FR-08 비교 범위, MVP 밖) + 입력 계약(P5-5 영속 형상) 기록. ruling 상수는
  `_TIER_PIN_MIN`/`_PENDING_RATIO_MIN`/`_EVIDENCE_STRONG_AT` 등 private 상수로 명명 고정
  ( Coordinator 승인 없는 변경 금지 주석). `RecommendationDraft` frozen dataclass(`slots=True`
  — P6-2 고정 어휘 dataclass 선례). `mean_score`는 scored 비면 미계산(gate 1이 먼저 발화 —
  나눗셈 0 위험 없음, tier 체인은 gate-1 불변식으로 안전 — 주석 기록).
- `backend/app/application/recommendation/__init__.py`: `derive_recommendation` +
  `RecommendationDraft` export(`__all__` — P6-1 `domain/recommendation/__init__.py` 관행 미러).
- `backend/tests/test_recommendation_policy.py`: 스펙 매트릭스 12항목 + R3 1건(아래 내역).
  `_row` helper는 세션 없이 in-memory `Evaluation` 생성(`reasoning="test"`, 고정 run id).

테스트 22건 내역(함수 14, parametrize ×9 포함):
① tier 경계 parametrize 9건(정확히 80/60/40 + 1_below: 80→PIN, 79→KEEP, [90,70]→PIN, 60→KEEP,
[70,50]→KEEP, 59→IMPROVE, [50,30]→IMPROVE, 40→IMPROVE, 39→ARCHIVE — gate 미발화 construction:
pending 0 + `_STRONG_EVIDENCE` 10종) ② gate 1 경계(n=3 pending 1 = 정확 1/3 → NEEDS_REVIEW +
summary exact) ③ gate 1 미발화(n=4 pending 1 = 0.25 → tier 진행 KEEP + MEDIUM) ④ 전부 pending
→ NEEDS_REVIEW(나눗셈 안전 + "no scored criteria" rationale) ⑤ gate 2 상충(90/85/30/25 — mean
57.5라도 NEEDS_REVIEW, summary exact) ⑥ gate 3 LOW(unique evidence < 3 + missing >= n/2 →
confidence LOW → mean 80이어도 NEEDS_REVIEW) ⑦ DELETE_CANDIDATE sweep(5_categories + 3_gate
경로 전수 — 산출 카테고리 != DELETE_CANDIDATE + 상수 회원 + 5종 집합 등가) ⑧ confidence
HIGH/LOW/MEDIUM construction 각각 ⑨ 합집합 결정론(중복 evidence/limitations 교차 → sorted(set)
exact + 독립 재계산 등가 + 중복 부재) ⑩ 빈 입력 ValueError(message match) ⑪ summary/rationale
추적성(strip 비어있지 않음 + summary exact + gate 사유 substring + 점수 목록 DEFAULT_PROFILE
순서 — shuffled 입력에도 profile order) ⑫ 결정론(동일 입력 2회 → draft 전 필드 동일 +
isinstance) ⑬ validator/frozen(5 draft 카테고리·confidence 상수 회원 + mutation →
FrozenInstanceError) ⑭ R3 None missing == 빈 리스트(worker decision 6).

무접촉: `docs/`(전부 — §7.7 체크포인트 기록은 Coordinator), frontend, 기존 테스트 전수
(`git status` 수정 파일 0), `domain/`(무수정 — P6-1 모델/상수 재사용만),
`application/evaluation/`(무접촉).

## Verification

`backend/`에서 실행, 전부 exit 0:

| Command/check | Result | Evidence |
|---|---|---|
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS | exit 0 |
| `.venv/Scripts/ruff.exe check .` | PASS | "All checks passed!" |
| `.venv/Scripts/ruff.exe format --check .` | PASS | "115 files already formatted"(신규 3 files는 `ruff format`으로 소거 후 재확인) |
| `.venv/Scripts/python.exe -m pytest` | PASS | **633 passed, 4 skipped**, 25.42s(기준선 611+4 + 신규 22) |
| baseline 확인(변경 전 pytest) | PASS | 611 passed, 4 skipped — 기준선 실측 확인 후 착수 |
| frontend `npm test` (무접촉 실측) | PASS | 76/76 passed (vitest, 6 files) |
| diff 한정성 | PASS | `git status --porcelain`: 신규 2경로만(`backend/app/application/recommendation/`, `backend/tests/test_recommendation_policy.py`), 수정 0 |
| rationale 렌더링 실측 | PASS | tier case + gate 3 case 실제 출력 inspect — 템플릿 결정론적, row 파생값만 포함, DELETE note는 NEEDS_REVIEW/ARCHIVE에서만 |

중간 실패 2건(수정 완료): ① `test_gate_one_not_fired_below_one_third_proceeds_to_tier`·
`test_summary_and_rationale_are_traceable`가 `_STRONG_EVIDENCE`(unique 10 → +1) 사용 시 신호
합이 +2(HIGH)인데 MEDIUM으로 기대해 실패 — worker 카운트 오류였다. 중립 대역(`_NEUTRAL_EVIDENCE`
= 3종 → 신호 0, 합 +1 → MEDIUM) 상수로 교체 후 통과. pytest가 적발한 수치 오류이며 최종 실행이
위 표의 633+4다. ② ruff B033(set literal 중복 — 중복 제거 테스트의 의도된 리터럴)가 C405와
순환 lint를 만들어, 독립 재계산 어서션을 중복 없는 set literal로 재구성해 해소.

## Worker decisions

1. **rationale (e) DELETE_CANDIDATE 규정 포함 조건** — 산출 카테고리가 `NEEDS_REVIEW` 또는
   `ARCHIVE_CANDIDATE`일 때만 규정 노트를 포함, 그 외(PIN/KEEP/IMPROVE)는 생략. 근거: 스펙이
   "tier 결과가 어떤 카테고리라도 관련 없으면 생략 가능 — 판단은 워커"라 위임; 이 두 카테고리가
   "왜 DELETE_CANDIDATE가 아닌가"라는 독자의 질문이 실제로 발생하는 위치다(보수적 삭제 정책과
   archive/삭제 경계, 정보 부족 시 삭제 여부). 나머지 카테고리에서 rationale는 row 파생값만으로
   간결하게 유지("row에서 파생되지 않은 사실 포함 금지" 규율과 정합).
2. **템플릿 문자열 ASCII** — 생성되는 summary/rationale 텍스트는 ASCII만 사용(` - ` 구분자,
   `->` 화살표). docstring의 em dash는 코드베이스 관행(evaluation/models.py 선례)대로 유지.
   근거: Windows 콘솔/인코딩 안전 + DB Text 컬럼 이식성. 스펙의 "영어 템플릿" 지시 범위 내 선택.
3. **비프로필 criterion 정렬 폴백** — 점수 목록 정렬 키는 `(DEFAULT_PROFILE index, criterion)`;
   프로필 밖 criterion은 프로필 뒤 알파벳 순. 근거: 정책은 영속 row를 소진하므로 rule-2 어휘
   검사를 재실행하지 않고(평가 시점 강제 완료), 결정론적 순서만 필요. 현행 프로필 외 criterion은
   발생하지으나(저장 경로는 rule-2 통과 row만), 직접 insert된 legacy 행에 대한 방어적 결정성.
4. **점수 목록 형태** — `"Scores:"` 헤더 + 항목별 `- criterion: score|deferred` 불릿(다중 행).
   스펙이 형태를 고정하지 않음; 감사 추적용으로 가독성이 높은 선택. summary는 스펙 예시와
   동일한 한 줄 형식.
5. **신호 표기** — 4신호 모두 부호가 붙은 서식(`{:+d}`)으로 중립도 `+0` 표시(일관된 감사 표기 —
   스펙 표의 "0"과 표기 차이만). 단수/복수 구분 없음("1 unique evidence ids") — 외양 이슈,
   후속 후보로 Risks 기록. 템플릿 문구 전체는 스펙이 워커 판단으로 위임한 범위.
6. **R3 방어 테스트 1건 추가** — 스펙 매트릭스 12항목 외 `missing_information_json=None`이 빈
   리스트로 취급됨을 pin하는 테스트 1건 추가(R-P2 입력 계약에 명시된 동작; None 경로 가드 —
   `len(None)` 크래시 방어). 신규 테스트 증가만 있으므로 기준선 위반 아님.
7. **신호 합 계산 오류의 정정 과정** — 위 Verification ① 참조. MEDIUM 기대의 근거(신호 합
   +1)를 주석에 명시해 재현 가능하게 기록.
8. **`mean_score` 타입과 tier 안전성** — `float | None`(scored 비면 미계산)으로 유지하고 tier
   체인은 gate-1 불변식(gate 1 미발화 → pending_ratio < 1/3 → scored 비어있지 않음)에 의존,
   코드 내 주석으로 기록. assert 미사용(런타임 불변식이므로), mypy는 커맨드 계약 외.

## Acceptance criteria

- [x] R-P2 모듈 형태 — `policy.py` 순수 함수 + frozen dataclass + `__init__` export; DB/LLM/
      Settings 없음; `reasoning` 미재인용, `grade` 무시 — 파일/테스트 ⑫⑬
- [x] R-P3 — gate 3종 순서 발화(pending 1/3 상충 LOW) + tier 80/60/40 경계 정확 — 테스트
      ①②③⑤⑥; ruling 상수 임의 변경 없음(상수명 고정 + 주석)
- [x] R-P3 — DELETE_CANDIDATE 산출 코드 경로 없음 + docstring에 결정 기록 — grep상 산출 불가
      (tier 체인 4분기 + NEEDS_REVIEW뿐) + 테스트 ⑦ sweep
- [x] R-P4 — 신호 4종 + 합산 임계(+2/-1) + FR-07 (LLM 라벨은 신호 1개, 출처 품질은 범위 밖
      기록) — 테스트 ⑧ + module docstring
- [x] R-P5 — sorted(set) 합집합, profile order 점수 목록, summary/rationale 템플릿, validator
      fast-fail, strip 방어 — 테스트 ⑨⑪⑬
- [x] R-P6 — 빈 입력 ValueError(message 정확) — 테스트 ⑩
- [x] R-P7 — rule-5 2차 이연: docstring 기록 + 이 보고서 노출(아래 Risks) — 오너 가시성 필수
      항목 충족
- [x] 테스트 매트릭스 12항목 전부(+R3 1건) — 22건, 위 내역 ①-⑭
- [x] 커맨드 계약 4건 exit 0; 기준선 611+4 → 633+4(신규만 증가, 기존 테스트 무수정)
- [x] frontend 무접촉 76/76 실측
- [x] 금지 사항: ruling 상수 변경 없음, DELETE_CANDIDATE 산출 경로 없음, row 파생 사실 외
      생성 없음(LLM reasoning 재인용 없음), 저장소 코드 실행/shell=True/GitHub 쓰기/시크릿
      로깅 없음, 무관 파일 변경 없음(git status 확인)

## Risks and limitations

- **rule-5 재이연(2차 — 오너 검토 필수)**: §6 :223 rule-5(인용 Evidence의 주장 관련성)는
  criterion↔fact category affinity 매핑이 PRD 근거 없어 미구현(P6-2가 이연한 그대로). 무의미한
  형식 검사는 검증 극장이므로 구현하지 않음(Agents 규칙 6). §7.7 체크포인트 기록 + 오너 보고서
  노출 대상(Coordinator).
- **FR-07 "출처 품질" 신호 범위 밖**: Evaluation row에 source 품질 정보가 없고 Evidence 조인을
  정책 순수성에 넣고 싶지 않음(R-P2). §7.7 한계 기록 + 후속 후보.
- **R-P3 상수 오너 검토 대상**: 임계값(80/60/40, 1/3, >=10/<3, +2/-1)은 ruling 상수이나
  실데이터 보정은 후속 검토 가능 — §7.7 체크포인트에 기록(Coordinator).
- **입력 계약 전제**: 정책은 P5-5 영속 형상(대문자 confidence_label, save path uppercased)을
  전제로 한다. 비영속 row(소문자 라벨 등)를 직접 전달하면 라벨 일관성 신호가 오집계된다 —
  P6-4 오케스트레이션은 영속 row만 전달해야 한다(문서화만 하고 방어적 upper()는 미도입 —
  입력 계약 엄격 유지).
- **템플릿 외양**: 신호 중립 표기 `+0`, 단수/복수 미구분("1 unique evidence ids") — 감사 추적
  텍스트의 외양 이슈, 기능 영향 없음. 후속 템플릿 정제 후보.
- **tier 체인의 None 의존**: `mean_score: float | None`이나 gate-1 불변식으로만 안전(주석
  기록). gate 순서가 바뀌면 재검토 필요 — 상수/순서 변경은 Coordinator 승인 대상이므로
  구조적으로 차단됨.
- **FK PRAGMA 공백 등 계승 한도**: 본 태스크는 스키마를 변경하지 않으므로 P3-1부터 기록된 한도를
  상속받는다(해당 없음에 가까움 — 순수 함수 모듈).

## Remaining work

- 없음(본 태스크 범위 내). 후속: P6-4(추천 저장/오케스트레이션 — UNIQUE 0..1 선행 조회,
  완료 조건 :169 영속 수준 강제, grounding 없는 run 정직 skip — R-P6 주석 참조), P6-5(결정
  서비스 — 사용자 DELETE_CANDIDATE 경로), P6-6(개선 명세서 MD), P6-7(문서화 — DEVELOPMENT.md
  §13 + §12 갱신 + schemas.py description 예시 1줄), P6-8(QA).
- §7.7 체크포인트 기록(Coordinator): R-P3 상수 + 오너 검토, FR-07 출처 품질 한계, R-P7
  rule-5 2차 이연.
- 제품오너 승인 필요 결정 사항: 없음(모든 결정이 spec/ruling 기반; worker decision 1-8은
  명시적 보고 대상이나 승인 블로커 아님).