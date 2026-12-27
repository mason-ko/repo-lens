# Phase 6-6: 개선 작업 명세서 Markdown 생성 (Improvement Spec Markdown) — Implementer Report

- Task ID: task_ddb564011e1c
- Dispatch ID: ctx_3088009674af
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

DEVELOPMENT_PLAN Phase 6 작업 7(`:166`) "개선 작업 명세서 Markdown 생성"과 MVP 성공 기준
PRD `:198` (item 9) "개선 작업 명세서를 생성할 수 있다"를 순수 생성 함수로 구현했다.
Coordinator ruling R-M1~R-M7을 그대로 구현했으며, 위임 판단 5건(worker decision)은 모듈
docstring과 아래 decision 절에 기록한다.

1. **`spec_markdown.py`(신규, R-M1/R-M2/R-M3/R-M7)** —
   `generate_improvement_spec_markdown(*, repository_full_name, recommendation,
   evaluations) -> str`:
   - **IMPROVE 전용 guard(R-M3)**: `recommended_category != "IMPROVE"` → ValueError
     (Flow D는 "개선 추천 저장소" 전용 — PIN/KEEP/ARCHIVE/DELETE/NEEDS_REVIEW 생성 거부;
     NEEDS_REVIEW 거부는 `:170` 철학 정합 — 명세서는 근거 sufficient한 개선 Targets 위에서만
     성립). `evaluations` 빈 입력 → ValueError (P6-3/P6-4 precondition 선례).
   - **순수 함수**: 파일 쓰기 없음(R-M1 — 표시/복사/저장은 Phase 7 UI 책임, Flow D
     "사용자가 복사"), DB/LLM/Settings 접근 없음. 호출자가 row를 로드해 전달한다.
   - **Target 선정(R-M4)**: 약점 criterion `score is not None and score < 60` — 로컬 상수
     `_IMPROVE_TARGET_BELOW = 60`(정책 tier `_TIER_KEEP_MIN = 60` 하한과 동일 기준, 정책
     private 상수 미import, 기준 출처를 docstring에 기록). 보류 criterion `score is None`은
     improvement target이 아니라 **정보 격리 항목** 별도 목록(`missing_information_json`
     내용 인용 — 저장된 한계 데이터, `:162` 정합). target 없음 + 보류 없음 →
     ValueError("no improvement targets"); target 없음 + 보류 있음 → "보류 해소" 중심
     명세서(decision 1).
   - **문서 구조(R-M5)**: 한국어 본문 + FR-11 절명 6개 순서대로(`## 개선 목표` /
     `## 관련 근거` / `## 작업 범위` / `## 금지 사항` / `## 기대 결과` / `## 완료 조건`) +
     헤더(`# 개선 작업 명세서 — {repository_full_name}`) + 메타데이터 블록(생성 출처 /
     분석 run id / 추천 카테고리 / overall confidence / 생성 경고 — Flow D `:61-62`
     경계 전파).
   - **내용 규율(R-M6)**: row 파생 값만 사용 — score/카테고리/상수/evidence id/label
     (DEFAULT_PROFILE 원문)/limitations/missing_information 텍스트. **LLM `reasoning`은
     인용하지 않는다**(P6-3 규율 미러 — 판단 해석은 policy 산출에 이미 반영). boilerplate
     금지 사항 문구 외 임의 사실 생성 금지.
   - **결정론(R-M7)**: 동일 입력 → 동일 출력 — criterion 목록 DEFAULT_PROFILE 순서
     (P6-3 정렬 선례, profile 밖 criterion 알파벳 폴백), evidence id/limitations/
     missing_information sorted(set) 합집합, 고정 템플릿. 한국어 본문 + criterion_id는
     영문 식별자 유지.
2. **`__init__.py` export(+4줄)** — `generate_improvement_spec_markdown` import +
   `__all__` entry(R-M2 — P6-3 패키지 export 관행 미러). docstring은 무수정(엄격 범위:
   export만 — 패키지 docstring의 P6-3 표기는 P6-7 문서화 태스크 후보로 기록).
3. **테스트** — `test_recommendation_spec_markdown.py` 17 test item(스펙 테스트 1-11
   매핑): 6개 절 순서·횟수 + 헤더/메타데이터, IMPROVE 전용 guard 5종 parametrize,
   evaluations 빈 입력 ValueError, target 경계 59/60 parametrize, 보류 criterion 격리
   (보류 해소 목표 + missing 인용 + 약점 목록 미포함 + 보류 row evidence id의 합집합
   미포함 — decision 3), 관련 근거 union + score 목록(profile 순서), 금지 사항 boilerplate
   전문 + limitations 반영, 기대 결과/완료 조건 ≥60 측정 서술 + criterion 나열,
   결정론(동일 입력 2회 + 입력 순서 역전), reasoning 미인용(고유 marker), target 없음
   ValueError + 보류 중심 명세서 분기(R-M4 — 2 test item). 임시 DB 불요(in-memory
   Evaluation/Recommendation row — P6-3 테스트 helper 관행 미러).

## Boilerplate 금지 사항 전문 (R-M5 — ruling 문구 기록)

```text
- 저장소의 스크립트나 바이너리를 실행하지 않습니다.
- 이 명시 범위의 외부 파일을 수정하지 않습니다.
- Git 히스토리 재작성, Force push, 삭제 등 파괴적 작업을 수행하지 않습니다.
- 사용자 승인 전 신규 의존성 추가를 금지합니다.
```

row limitations가 있으면 계속 "- 평가에 기록된 limitation (작업 시 계속 반영):" 하위
블록(작업 범위와 동일한 sorted(set) 합집합 — decision 2)이 이어서 나온다. 생성 경고 전문:
"AI 파생 초안 — 사용자 검토 필요; RepoLens는 코드를 수정하지 않으며, 이 문서는 외부 코딩
Agent에 사용자가 복사·전달하기 위한 것이다" (Flow D `:61-62`).

## Files

- `backend/app/application/recommendation/spec_markdown.py`: 신규 —
  `generate_improvement_spec_markdown`(R-M1~R-M7) + ruling 상수(`_IMPROVE_TARGET_BELOW`)
  + boilerplate 상수 + 결정론 헬퍼(profile 순서 sort key, label display).
- `backend/app/application/recommendation/__init__.py`: export 추가(+4줄 — import +
  `__all__` entry). 외무수.
- `backend/tests/test_recommendation_spec_markdown.py`: 신규 — 테스트 17 item.
- 기존 파일 무수정: policy/persistence/services/도메인 모델/마이그레이션/frontend 모두
  git status 무변경 확인(신규 module 1 + `__init__` export + 테스트 파일 1로 한정 —
  범위 준수).

## Verification

`backend/`에서 실행, 전부 exit 0:

| Command/check | Result | Evidence |
|---|---|---|
| `.venv/Scripts/python.exe -m pip install -e ".[dev]"` | PASS | exit 0 (재설치, dependency 변경 없음) |
| `.venv/Scripts/ruff.exe check .` | PASS | "All checks passed!" |
| `.venv/Scripts/ruff.exe format --check .` | PASS | 신규 2파일 미포맷 감지 → 신규 2파일에만 `ruff format` 적용(`__init__.py`의 수정분은 이미 ruff 규격 충족 — unchanged) → "123 files already formatted" exit 0 |
| `.venv/Scripts/python.exe -m pytest` (변경 전 기준선) | PASS | `656 passed, 4 skipped` (스펙 기준선 확인) |
| `.venv/Scripts/python.exe -m pytest` (변경 후 최종) | PASS | **`673 passed, 4 skipped`** — 기준선 656 + 신규 17, 신규 테스트만 증가 |
| `pytest tests/test_recommendation_spec_markdown.py -v` (단독) | PASS | 17 passed in 0.41s |
| frontend | NOT RUN | git status frontend 무변경(76/76 불변 — 무접촉 확인) |
| smoke run (mixed case 샘플 생성) | PASS | 6절 순서 + 메타데이터 + 보류 격리 + decision 2(보류 evidence 미합집합) + boilerplate 전문 출력 확인 (UTF-8 콘솔) |

## Acceptance criteria

- [x] FR-11 6절 Markdown 명세서 생성(`:168-175`) — 절명 정확·순서·횟수 테스트 + smoke 출력
- [x] MVP 성공 기준 item 9(`:198`) — 개선 작업 명세서 생성 capability (순수 함수 + 테스트)
- [x] Flow D 경계(`:61-62`) — 자체 코드 수정 없음(순수 문자열 반환, 파일 쓰기/DB/LLM 없음)
  + 생성 경고 문구의 외부 Agent 경계 전파
- [x] IMPROVE 전용 guard(R-M3) — 카테고리 5종 거부 parametrize 테스트
- [x] 커맨드 계약 exit 0 — 위 Verification 표 (최종 **673 passed + 4 skipped**)
- [x] 범위 한정 — 신규 module 1 + `__init__` export + 테스트 파일 1, 기존 파일 무수정

## Worker decisions (Coordinator 기록 후보)

1. **R-M4 "target 없음" 분기**: 전부 ≥60 + 보류 없음 →
   `ValueError("no improvement targets: ...")`; 전부 ≥60 + 보류 있음 → "보류 해소" 중심
   명세서(6개 절 모두 존재, 목표/기대 결과/완료 조건이 보류 해소 중심, weak-target 절은
   생략 — decision 5). 두 분기 모두 테스트(test 11 매핑 2 item).
2. **작업 범위/금지 사항 limitation + missing_information row scope**: **target rows**
   (weak + 보류)의 sorted(set) 합집합 — fine row(≥60)는 작업을 정의하지 않아 제외. 보류 row의
   missing_information은 두 곳에 인용: 개선 목표(R-M4 item 인용, row 순서 그대로) + 작업
   범위(sorted(set) inventory) — 동일 저장 데이터의 다른 framing.
3. **관련 근거는 weak-row 전용 scope**: R-M5 문구("약점 criterion row들이 인용한
   evidence_ids 합집합") 문자 그대로 — 보류 중심 명세서(weak row 없음)에서 해당 절은
   "없음" 표기, 보류 row evidence id는 합집합에 포함하지 않는다(그 evidence는 결측 정보와
   관련, 목표/범위 절에서 missing_information으로 인용). Evidence enrichment(파일 경로 등)
   는 Phase 7 UI(Evidence Explorer) 책임.
4. **Criterion label 표시**: 개선 목표/기대 결과 행은 `criterion_id (label)`
   (DEFAULT_PROFILE label 원문), 관련 근거 score 목록과 완료 조건 나열은 bare
   `criterion_id`(compact inventory). profile 밖 criterion은 label이 없어 bare id
   (창작 없음).
5. **빈 하위 블록 생략**: limitations/missing_information 합집합이 비면 해당 하위 블록은
   생략(6개 FR-11 heading은 항상 존재 — "없음" placeholder 창작 없음). 완료 조건
   weak-target 절은 weak target이 없을 때 생략(보류 중심 명세서는 보류 해소 절만).

## Risks and limitations

- **파일 쓰기 없음(R-M1)**: 명세서는 문자열 반환만 — 표시/복사/저장은 Phase 7 UI 책임
  (Flow D "사용자가 복사"). 디스크 쓰기 인프라는 근거 부재로 미도입(AGENTS — 불요 인프라
  금지).
- **Evidence enrichment 없음**: 관련 근거는 id 인용만(파일 경로 등은 Phase 7 UI
  Evidence Explorer 책임 — 스펙 범위 밖 명시).
- **profile 밖 criterion**: label 없음(bare id) + 알파벳 폴백 정렬 — DEFAULT_PROFILE
  어휘 강제는 app-layer(P6-2)이고 생성기는 profile 밖 criterion을 거부하지 않는다
  (P6-3 정책과 동일 내성).
- **콘솔 인코딩(환경 노트)**: 생성 Markdown의 em dash(—)·가운뎃점(·)은 Windows 기본
  콘솔(cp949) 출력에서 UnicodeEncodeError — 모듈 자체는 str을 정상 반환(테스트/smoke는
  UTF-8로 검증). Phase 7 UI/API 표시 계층이 인코딩 경계이며 제품 리스크 아님.

## Remaining work

- Phase 6-7(문서화 — DEVELOPMENT.md §13 + §12 갱신 + schemas.py description 예시;
  recommendation 패키지 docstring의 P6-3 표기 갱신 후보), P6-8(QA) — 후속 태스크.
- 명세서 파일 쓰기/저장, Evidence enrichment, Decision History UI, API/UI
  (Phase 7 — R-M1/스펙 범위 밖).