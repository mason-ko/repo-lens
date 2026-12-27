# Phase 6-7 문서화 — Implementer Report

- Task ID: task_39d381a52e05
- Dispatch ID: ctx_adb358ae30cf
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

`docs/DEVELOPMENT.md`에 §13(Recommendation & Decision, Phase 6)을 pure insertion으로 삽입했다 —
H2 개요 1단락 + H3 9절(13.1 개요·파이프라인 ~ 13.9 한계·보류), Coordinator 지시 subsection
사양을 절별 그대로 반영했다. §12에는 외과적 최소 수정 3건을 적용했다(:805 표 행 prompts
행번호 실측 치환, :831 eval-v1→eval-v2 + 이력 비고 1건, :1010-1015 R1/R2 bullet의 rule-2
fulfilled/criterion 어휘/rule-5 보류 지속 갱신)하고, 인용 출처 표에 P6-1~P6-6 보고서 행 6건을
추가했다(P5-6 배치 관행: phase-report 행 그룹, infra 행은 말단 유지). 코드 변경은
`schemas.py` description 예시 1건('code_quality'→'technical_depth' — ruff format 88자 한계로
Field 인자 줄바꿈 수반, 내용 문자열은 지시문 그대로)과 `recommendation/__init__.py` docstring
(line 1 + 첫 문장, Phase 6-3/6-6)뿐이다. 검증: 백엔드 커맨드 4건 전부 exit 0, pytest
`673 passed, 4 skipped` 기준선 유지, 오염 스캔 0 hit, 범위 3파일, §13 인용 23건 재검증 PASS.

## Files

- `docs/DEVELOPMENT.md` (+326/-8, numstat 실측; 1065→1383 줄): §13 신규 삽입(:1034 H2,
  :1053-1339 H3 9절), §12 정정 3건(부록 A), 인용 출처 행 6건 추가(표 `^| ` 행 34→40).
- `backend/app/application/evaluation/schemas.py` (+2/-1): :38-41 `EvaluationCriterion.criterion`
  Field description 예시 'code_quality'→'technical_depth'(+ formatter 줄바꿈 — worker 결정 1).
  동작 변경 없음(JSON schema 메타데이터 표시 문자열).
- `backend/app/application/recommendation/__init__.py` (+5/-4): docstring line 1
  "Recommendation classification policy and improvement spec generator (Phase 6-3/6-6)." +
  첫 문장에 task 7(:166)·`generate_improvement_spec_markdown` 추가(P6-6 보고서가 P6-7 후보로
  플래그한 항목). 나머지 문장 무수정(R-C5 최소 수정).

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| `pip install -e ".[dev]"` (cwd `backend/`) | PASS | exit 0 |
| `ruff check .` | PASS | `All checks passed!` exit 0 |
| `ruff format --check .` | PASS | `123 files already formatted` exit 0(schemas 줄바꿈 수정 후 재실행) |
| `pytest` | PASS | `673 passed, 4 skipped, 1 warning in 26.18s` exit 0 — 기준선 673+4 유지 |
| collect — 신규 테스트 파일 7종 | PASS | 합계 75: models 8 + profile 5 + policy 22 + persistence 7 + orchestration 5 + decision 11 + spec_markdown 17(파일별 합산 일치) |
| collect — 기존 변경 파일 6종 | PASS | 합계 89(P5-6 기록 84 +5): `test_evidence_validation` 8→12(rule-2 +4), `test_context_builder` 22→23(criteria +1) — 산술 정합: 593+75+5=673 |
| 오염 스캔(추가된 333줄) | PASS | hit 0(CJK 4e00-9fff / 가나 3040-30ff / 키릴 0400-04ff / 태국 0e00-0e7f / ZWSP; 한글은 스캔 제외 — 문서가 한국어). 양수 컨트롤(True)/음수 컨트롤(Hangul·문서 기호 False) 통과. worker 결정 10(메서드 기록) |
| H2/H3 카운트 | PASS | H2 13→14, H3 8→17(13.1-13.9 전부 존재 — grep 관측) |
| 인용 출처 행 카운트 | PASS | `^| ` 행 34→40(+6 P6 행) |
| `git diff --check` | PASS | exit 0(공백 오류 없음; LF→CRLF warning은 autocrlf 고지 — 작업트리 LF 유지, CRLF 0 관측) |
| `git status` 범위 | PASS | 변경 3파일뿐(부록 목록과 일치) |
| EOF 위생 | PASS | DEVELOPMENT.md 마지막 바이트 `\|`(trailing newline 없음 — 기존 상태 보존), LF 유지 |
| §13 인용 재검증 | PASS | 23/23(부록 B — 전부 `awk NR==n` 실측 출력 대조) |
| 커밋 해시 검증 | PASS | `f759805`(P6-1)/`54c713f`/`1994f7e`/`baae728`/`c8ad6fb`/`b082027` — git log 관측 |
| GitHub grep(Phase 6 모듈) | PASS | hit 0(case-insensitive) — 완료 조건 :172 매핑 근거 |
| router 표면 무변경 | PASS | `main.py:25` = health/repositories/evidence만; `app/api/**`·`main.py` 최근 변경 cb21592(P4-3) — git log 관측 |
| 프론트엔드 무변경 | PASS | `frontend/**` git diff 0줄(스위트 76/76은 P6 보고서 기록 인용 — 이 태스크 커맨드 계약은 백엔드 4건, worker 결정 7) |
| `eval-v1` 잔존 점검 | PASS | 의도된 2곳만: §13.2 bump 서술(:1108) + P5-2 인용 행(:1369 — R-C2 항목 4 보존) |

## Acceptance criteria

- [x] R-C1 §13 pure insertion — H2(:1034) + 9개 H3, Coordinator subsection 사양(13.1 파이프라인/
  정책 엔진·no LLM, 13.2 프로필·criteria 절·rule-2·eval-v2, 13.3 tier/gate/confidence/DELETE
  unreachable, 13.4 저장·오케스트레이션, 13.5 결정 서비스·분리, 13.6 명세서 생성기, 13.7 모델·
  migration, 13.8 검증·기준선, 13.9 한계 7건) 절별 반영
- [x] R-C2 §12 외과적 수정 3건 + 이력 비고(부록 A 전문); P5-2 행 "eval-v1" 보존(항목 4)
- [x] R-C3 인용 출처 행 6건(task id + commit 해시 git log 검증, 용도 = 각 보고서 Summary 1줄 압축)
- [x] R-C4 schemas description 예시 → 'technical_depth'(둘 다 유효한 DEFAULT_PROFILE id —
  profile.py:74-84 관측); description 외 변경 없음
- [x] R-C5 `__init__.py` docstring line 1(policy + spec generator, Phase 6-3/6-6) + 최소 본문
- [x] R-C6 모든 행번호 작성 시점 실측(grep/awk/sed 확인) + symbol 병기; 행번호는 보조
  (path+symbol 권위 — P5-6 결정 계승)
- [x] 검증 커맨드 계약 4건 exit 0, pytest 673+4 불변(description 변경은 테스트 무영향 —
  'code_quality'의 테스트 언급은 negative 입력뿐: test_evaluation_profile.py:88,
  test_evidence_validation.py:263/:292 관측)
- [x] 보고서(REPORT_PROTOCOL 형식 + 태스크 요구 부록) + `worker_done` 1건

## Risks and limitations

- §13에는 행번호 인용이 약 200곳이다 — 전부 작성 시점 실측(부록 B에 23건 스팟리스트, 전체는
  작성 중 grep/awk ledger)이지만 향후 코드 변경 시 drift한다. 완화: path+symbol 권위 관행.
- 부록 C의 stale 참조(§12 내 drifted 행번호·head 마커·"§7.6은 아직 존재하지 않아")는 스코프
 상 보존된다 — 차기 문서화 패스 후보.
- PROJECT_CONTEXT §7.6 결정 6(:171) 기록은 rule-2 fulfilled로 부분 stale이다 — 갱신은
  Coordinator 체크포인트(§7.7 기록) 작업이며 이 태스크 범위 밖이다.
- schemas.py Field() 호출 형식 변화(줄바꿈)는 cosmetic이다 — ruff check·format 통과, 동작 무변경.
- 1 warning은 §12.3 기록(Starlette/httpx2 deprecation)과 동일 건수다 — 이 실행에서 의존성
  변경 없음(worker 결정 6).

## Remaining work

- P6-8 QA gate(Coordinator dispatch).
- PROJECT_CONTEXT §7.7 기록(Coordinator 체크포인트): R-P3/R-P4 ruling 상수, rule-5 2차
  보류, §7.6 결정 6 staleness, "generous schema" 인용 체인 관측(부록 C).
- Phase 7 제품 항목: 추천·결정·명세서 UI 연결(FR-09/FR-10/FR-11), 재평가 훅(R-S4.7),
  rule-5 구현(+ criterion↔fact affinity 매핑 결정), weak-row Evidence enrichment,
  criterion 공백 정규화 후보, Decision History screen.
- README 갱신은 이 태스크 spec상 범위 밖이다.

## Worker 결정 기록

1. **schemas formatter 줄바꿈**: R-C4 새 description 행이 88자를 넘어 `ruff format --check`가
   인자 분리를 요구했다(수정 전 exit 1 관측). formatter 제안 형태 그대로 적용 — description
   문자열 내용은 지시문과 동일하고 Field 메타데이터 표시만 다듬었다. 검증 계약(4건 exit 0)이
   우선이며 동작 변경은 없다.
2. **`__init__.py` 본문 최소 수정**: R-C5 지시대로 line 1 + 첫 문장만 개정; 원 purity 문장
   ("Pure policy — no database, no LLM, no ``Settings`` (R-P2); persistence and orchestration
   are P6-4.")은 무수정 보존 — export 2모듈 모두에 여전히 참이다(spec_markdown purity =
   R-M1/R-M3 관측).
3. **§12 stale 행번호 보존**(부록 C 목록): P5-6 관행(행번호는 보조, path+symbol 권위)과
   R-C2 스코프(지정 3건) 준수는 — 지정되지 않은 drift는 치환하지 않고 보고서에 기록한다.
4. **P5-2 인용 행 "eval-v1" 보존**: R-C2 항목 4 명시(과거 기록 — P5-2가 실제로 보고한 버전).
5. **§13.7 "PROJECT_CONTEXT 7.4 decision 6" 표현**: underlying 참조가 관측 PROJECT_CONTEXT
   본문과 불일치(부록 C)하므로, §13은 이를 사실 단정이 아니라 "docstring이 …를 인용하는
   관례 체인"으로 기술한다(코드 3곳의 기존 인용 체인 반영). Coordinator 기록 대상 플래그.
6. **§13.8 warning 서술**: "1 warning은 §12.3 이고 계승 비이다" — 동일 건수(1) + 이 실행에서
   의존성 변경 없음(pip install -e는 기존 editable 재인식). P6 보고서별 warning 비고를
   새로 검증하지 않았으므로 §12.3 기록에 근거한 표현으로 제한했다.
7. **프론트엔드 76/76**: P6 보고서 기록 인용 + 자체 `frontend/**` git diff 0줄 관측으로
   표기 — 이 태스크 커맨드 계약(백엔드 4건)으로 frontend 스위트를 실행하지 않았다.
8. **13.1 표 형식**: §12.1의 2열 "단계 | 모듈 경로" 관행 미러(3열 미사용).
9. **13.8 기준선 수치 출처**: 증가 추이는 보고서 §Verification 실측 인용(권위), 자체 collect
   측정은 신규 75건·기존 6파일 89건(=P5-6 기록 84 +5)으로 산술 정합(593+75+5=673) 확인 후
   기재. 파일별 증가 분해(evidence_validation +4, context_builder +1)는 collect 실측이다.
10. **오염 스캔 메서드**: `grep -P`는 로케일 오류("-P supports only unibyte and UTF-8
    locales")로 불가; 파이썬 stdin 파이프 1차 시도는 인코딩 아티팩트(249 false hit — stdin이
    레거시 로케일 코덱으로 UTF-8 바이트를 오decode, 출력 round-trip 때문에 육안상 깨끗해 보임)
    로 기만했다. 최종: subprocess capture + 명시 utf-8 decode → 0 hit/333줄, 컨트롤 통과.
    재현 가능한 형태(부록 B 아래 명령)로 기록한다.
11. **§12.4 bullet 제목 개정**: "스키마 엄격도·평가 항목 어휘 보류(R1/R2)" → rule-2 fulfilled
    상태를 반영한 제목으로 교체; 잔존 참조 0 관측("R1/R2" 0건, "전용 후속 태스크" 0건 — grep).
12. **:172(GitHub 쓰기 0) 근거**: Phase 6 모듈 github grep 0건 + main.py:25 router 표면
    (health/repositories/evidence) + `app/api/**` 최근 변경 P4-3(cb21592) — 쓰기 경로가
    구조적으로 없음. AGENTS.md MVP 안전 규칙 인용 병기.

## 부록 A: §12 정정 old/new 전문

### 정정 1 — §12.1 표 행(구 :805)

old:
```
| Prompt Version — `PROMPT_VERSION` / `build_evaluation_messages` | `backend/app/application/evaluation/prompts.py:23` / `:57` |
```
new:
```
| Prompt Version — `PROMPT_VERSION` / `build_evaluation_messages` | `backend/app/application/evaluation/prompts.py:35` / `:70` |
```
근거(실측): `PROMPT_VERSION` = prompts.py:35(`"eval-v2"`), `def build_evaluation_messages`
= prompts.py:70.

### 정정 2 — §12.1 Prompt 단락(구 :831) + 이력 비고

old(:831 1행):
```
**Prompt**(P5-2): `PROMPT_VERSION = "eval-v1"` — `AnalysisRun.prompt_version` 컬럼에 기록된다
```
new(1행):
```
**Prompt**(P5-2): `PROMPT_VERSION = "eval-v2"` — `AnalysisRun.prompt_version` 컬럼에 기록된다
```
inserted(구 :834 "~가 채운다)." 다음, 2행):
```
이력 비고: v1→v2 bump는 P6-2 criterion 어휘 도입이다(system prompt criterion id 지시 +
context criteria 절 — prompts.py:15-22·:30-34; v1 기록은 free text 컬럼이라 보존, §7).
```
근거(실측): prompts.py:35 `"eval-v2"`, :15-22 docstring(P6-2 addition), :30-34 주석(v1
records stay), ARCHITECTURE §7 :238 bump 문장.

### 정정 3 — §12.4 R1/R2 bullet(구 :1010-1015)

old(6행):
```
- **스키마 엄격도·평가 항목 어휘 보류(R1/R2)**: `extra="forbid"`는 현행 유지 — 미지정
  field는 거부 대신 무시된다(P5-3 worker 결정 4; R1 체크포인트 재검토 예약). rule-2
  (허용된 평가 항목 어휘) / rule-5(인용 Evidence가 주장과 무관하지 않은지에 대한 최소
  규칙 검증 — ARCHITECTURE §6 :220/:223) 체크는 부재이다 — P5-4 scope flag(보고서 Risks
  5), 전용 후속 태스크로 예약된다(R2). `criterion`은 자유 문자열이다(String(64) 관대 —
  P5-5 worker 결정 7).
```
new(9행):
```
- **스키마 엄격도 보류(R1) — 어휘 체크(rule-2)는 P6-2에서 fulfilled, rule-5는 보류 지속**:
  `extra="forbid"`는 현행 유지 — 미지정 field는 거부 대신 무시된다(P5-3 worker 결정 4;
  R1 체크포인트 재검토 예약). rule-2(허용된 평가 항목 어휘 — ARCHITECTURE §6 :220) 체크는
  P6-2가 fulfilled 했다(`CriterionValidationError` ⊂ `EvidenceValidationError` 프로필 어휘
  strict 검증 — §13.2), `criterion`은 더 이상 자유 문자열이 아니다(String(64)는 저장 레이어
  폭 선언일 뿐 — domain/evaluation/profile.py:26-28, 어휘 강제는 app-layer). rule-5(인용
  Evidence가 주장과 무관하지 않은지에 대한 최소 규칙 검증 — ARCHITECTURE §6 :223)는 여전히
  부재이다 — criterion↔fact category affinity 매핑이 미정이고(P6-2 Risks), 보류 기록은
  PROJECT_CONTEXT §7.6 결정 6(:171) owner review 대상이다(§13.9).
```
근거(실측): validation.py:50(서브클래스)/:108-124(rule-2 strip 후 strict match),
profile.py:26-28(String(64) generous·app-layer enforcement), PROJECT_CONTEXT.md:162(§7.6
존재)·:171(결정 6 = rule-2/5 보류 owner review 기록), P6-2 보고서 Risks :183-195.
R1(`extra="forbid"` 현행 유지) 부분은 유효하여 보존했다.

## 부록 B: §13 인용 재검증 목록(23건 — 전부 PASS)

작성 후 `awk 'NR==n'`로 행 내용을 재출력해 대조했다(전부 실측):

| 인용 | 실측 내용 |
|---|---|
| prompts.py:35 | `PROMPT_VERSION: Final[str] = "eval-v2"` |
| prompts.py:70 | `def build_evaluation_messages(context: dict) -> list[ChatMessage]:` |
| profile.py:71 | `DEFAULT_PROFILE: EvaluationProfile = EvaluationProfile(` |
| profile.py:89 | `PROFILE_CRITERION_IDS: frozenset[str] = frozenset(` |
| validation.py:50 | `class CriterionValidationError(EvidenceValidationError):` |
| validation.py:108 | `def _validate_criterion_vocabulary(evaluation: EvaluationCriterion) -> None:` |
| validation.py:127 | `def validate_evaluation_result(` |
| policy.py:95 | `_TIER_PIN_MIN = 80` |
| policy.py:150 | `def derive_recommendation(evaluations: Sequence[Evaluation]) -> RecommendationDraft:` |
| spec_markdown.py:149 | `def generate_improvement_spec_markdown(` |
| spec_markdown.py:228 | `lines.append("## 개선 목표")` |
| spec_markdown.py:311 | `lines.append("## 완료 조건")` |
| recommendation_persistence.py:59 | `def save_recommendation(` |
| recommendation_orchestration.py:65 | `def generate_recommendation(` |
| decision_persistence.py:83 | `def record_decision(` |
| decision_persistence.py:150 | `def get_current_decision(session, repository_id) -> UserDecision \| None:` |
| decision_persistence.py:169 | `def list_decision_history(session, repository_id) -> list[UserDecision]:` |
| models.py:105 | `class Recommendation(Base):` |
| models.py:135 | `class UserDecision(Base):` |
| context.py:156 | `def _criteria_section() -> list[dict[str, Any]]:` |
| context.py:455 | `"criteria": _criteria_section(),` |
| test_decision_persistence.py:425 | `def test_record_decision_does_not_overwrite_recommendation(` |
| test_decision_persistence.py:458 | `def test_ai_recommendation_write_does_not_touch_user_decisions(` |

그 외 §13 인용(상수 블록 policy.py:93-105, 게이트 :237-267, union :184-188, signal :190-235,
방어 :333-336; spec 가드 :180-204, 섹션 :245/:266/:284/:295, worker 결정 :63-90, 상수
:100-133; persistence :81-125; orchestration :13-41/:86-121; decision ruling :14-65, stmt
:160-183; models docstring :11-39, 상수 :61/:75/:78/:92, :117-147; migration :16-17;
context :424-458; validation :46-59/:109-158; prompts :15-44; PRD :57-61/:101-112/:124-175/
:198; ARCHITECTURE :131-196/:197-226/:227-239/:207/:220/:223/:238/:256; DATA_MODEL
:104-137/:165-175/:183; DEVELOPMENT_PLAN :154-172; PROJECT_CONTEXT :139/:162/:171)은 전부
작성 중 이 세션의 awk/grep 출력으로 확인했다.

오염 스캔 재현 명령(worker 결정 10):
```
git diff -U0 -- docs/DEVELOPMENT.md backend/... | python -c "subprocess capture + decode('utf-8');
ranges=[(0x4e00,0x9fff),(0x3040,0x30ff),(0x0400,0x04ff),(0x0e00,0x0e7f),(0x200b,0x200b)]"
→ added lines: 333, contamination hits: 0 (controls: CJK True / hangul False / symbols False)
```

## 부록 C: 보존 stale 참조 목록 + 인용 discrepancy 관측

### C-1. 스캔 후 보존한 stale 항목(R-C2 지정 3건 외 — 관행상 치환 금지, 차기 패스 후보)

이전 행번호 기준(편집 후 :831 부 +2, :1010 부 +4, §13 삽입으로 인용 출처 :1029→:1341 이동):

1. §12.1 표 :804(구) `context.py:399` → `build_evaluation_context` 현행 context.py:424(실측).
2. §12.1 :799(구) "context.py:422-423"(빈 evidence ValueError) → raise 현행 context.py
   :449-450(실측).
3. §12.1 표 :809(구) `validation.py:89` → `validate_evaluation_result` 현행 validation.py:127
   (실측; `validate_evidence_references`는 :62).
4. §12.1 표 :814(구) `023842aaa24a(head)` 마커 → head 현행 `f24cf6cbae63`(P6-1). 시점 기록
   관행 보존(§11.1/§12.3 "Phase 4/5 시점 기록" 선례) — Phase 6 전이는 §13.7이 기록한다.
5. §12.1 :836(구) `prompts.py:26` → `EVALUATION_SYSTEM_PROMPT` 현행 prompts.py:38(실측).
6. §12.1 :838(구) `prompts.py:57` → `build_evaluation_messages` 현행 prompts.py:70(실측).
   (:805 표 행은 R-C2 지정으로 치환 — 단락 행번호 참조는 비지정이라 보존.)
7. §12.1 :865-866(구) `context.py:161`(str(item.id)) / `validation.py:89` → 현행 context.py
   :186 / validation.py:127(작성 중 측정 ledger).
8. §12.4 R3/R4 bullet(구 :1022, 현행 :1027) "§7.6은 아직 존재하지 않아" → §7.6은 현행
   PROJECT_CONTEXT.md:162에 존재(실측). R-C2 비지정 — 보존, Coordinator/차기 패스 플래그.
9. §12.3 :939-947/:980-981(구) 과거 pytest 기록(593+4 등) → 보존(과거 사실; Phase 6 추이는
   §13.8이 기록).
10. 인용 출처 P5-2 행 "Prompt Version \"eval-v1\""(구 :1057, 현행 :1369) → R-C2 항목 4에
    따라 보존.

### C-2. 코드 수준 인용 discrepancy 관측(범위 밖 — 코드 무수정, Coordinator 플래그)

- `recommendation/models.py:138`/`:140`·`decision_persistence.py:40`/`:48`이 DATA_MODEL
  :131(recommendation_id nullable)/:132(decision_reason nullable)를 인용 — 실측 행은
  :132/:134(off-by-one; 기존 코드 관행 체인).
- "PROJECT_CONTEXT 7.4 decision 6 (generous schema)" 인용(`recommendation/models.py:23`,
  `analysis/models.py:33-34` 선례, migration `f24cf6cbae63` :44) — PROJECT_CONTEXT §7.4
  결정 6(:139) 실측 본문은 "Execution model"이고 "CHECK/generous/관대" 텍스트는
  PROJECT_CONTEXT.md 내 0 hit. §13.7은 이를 관례 체인으로 기술한다(worker 결정 5).
- `spec_markdown.py:121`/`:129`의 "Flow D :61-62" 인용 — 실측 Flow D 블록은 PRD :57-61
  (:62는 다음 절 공백). §13.6은 코드 인용(:61-62)을 미러하고, 개요/13.9는 실측 블록 범위
  (:57-61)를 사용한다.
- `profile.py:4-5`가 자체 기록한 off-by-one: P6-2 spec이 PRD FR-05 항목을 :104-114로
  인용했으나 현행 문서는 :103-112(실측 — §13.2는 :103-112 인용).
- `decision_persistence.py:57-58`/`:157`/`:175`의 "DATA_MODEL :172-173" 블록 인용 중
  "Repository 1 --- N UserDecision" 행은 실측 :173(:172는 AnalysisRun 1---0..1
  Recommendation) — 블록 범위 인용으로 허용 범위.