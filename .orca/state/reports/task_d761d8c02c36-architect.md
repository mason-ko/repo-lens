# Phase 0-A: 스택 결정 9건 PROJECT_CONTEXT 기록 및 DATA_MODEL 리뷰 마감 — Architect Report

- Task ID: task_d761d8c02c36
- Dispatch ID: ctx_8bc4460d5c49
- Report outcome: SUCCEEDED
- Date: 2026-12-21

## Summary

확정된 스택 결정 9건(사용자 확인 포함)과 lockfile 전략을 `docs/PROJECT_CONTEXT.md` §7에 새 부절
`### 7.1 Phase 0 stack decisions (2026-12-21)`(:79–93)로 기록했다. 편집은 순수 추가(+16/−0, 단일
hunk `@@ -77,0 +78,16 @@`)로 기존 §1~§7 내용을 일절 수정하지 않았고, 파일 관례(영어 본문, backtick
경로, 말미 LF)를 유지했다.

`docs/DATA_MODEL.md` 전문을 PRD.md·ARCHITECTURE.md와 대조 리뷰했다. 하드 모순 0건. 알려진 N1 항목
(`missing_information`/`model_parameters`)을 file/line 수준으로 확정 확인했고, 새로 관찰 사항 5건
(O-A~O-E)을 기록했다. 설계 문서 4종(PRD/ARCHITECTURE/DATA_MODEL/DEVELOPMENT_PLAN)은 읽기 전용으로
다뤄 수정하지 않았다 — 불일치 수정은 제품 소유자 결정 사안이다.

## 1. PROJECT_CONTEXT.md 편집 기록

- 위치: `docs/PROJECT_CONTEXT.md` §7 Decisions 말미에 부절 추가 — `### 7.1 Phase 0 stack decisions (2026-12-21)` (:79–93). 기존 표(§7 :72–77)는 무수정.
- 도입부(:81): "Phase 0 구현 착수 전 확정" 성격 + `docs/DEVELOPMENT_PLAN.md` Phase 0 작업 2–3 대응 + 버전 매트릭스 출처(`.orca/state/reports/task_109e9dc86b0f-architect.md`, 조사일 2026-12-21) 명시.
- 결정 9건 기록(:83–91):
  1. Python 3.13.5 — venv는 명시적 `py -3.13 -m venv .venv` 생성, PATH `python`(3.11.9) 미사용
  2. Node 26 LTS — 26.15.1로 업그레이드 (**user-confirmed 2026-12-21** 명시; 실제 업그레이드 실행은 별도 태스크 P0-B)
  3. React Router 8.5.5 — `engines node >=22.22.0` 조건은 Node 26에서 충족 (**user-confirmed 2026-12-21** 명시)
  4. 패키지 관리자 — 백엔드 pip + venv, 프론트엔드 npm(Node 동봉)
  5. 백엔드 lint/format — ruff 0.17.8
  6. 프론트엔드 테스트 러너 — vitest
  7. 저장소 구조 — 단일 저장소, `backend/` + `frontend/` 2-패키지
  8. pytest 9.x 생태계 호환성 확인 — P0-6 실행 시점으로 이월
  9. TypeScript 버전 — P0-4 스캐폴딩 시점으로 이월 (조사 매트릭스 기준 TS 7.1.2 stable)
- lockfile 전략(:93, Coordinator 관례): 백엔드 = `pyproject.toml` 정확한 버전 고정, 프론트엔드 = `package-lock.json` 커밋. 기존 §4 "Exact versions are pinned in Phase 0 via lockfiles"(:46)와 정합.
- 언어/스타일: 파일 기존 관례대로 영어 본문, backtick 경로/코드, 범위 표기 en-dash(Phase 0–tasks 2–3) 사용.

## 2. DATA_MODEL.md 리뷰 결과 (PRD.md·ARCHITECTURE.md 대조)

리뷰 방식: 한국어 원문 대조 정성 검증. 줄번호는 현재 작업 트리 기준(DATA_MODEL 185줄, PRD 200줄, ARCHITECTURE 300줄 — 전부 HEAD와 동일, 미수정).

### 2.1 일치 항목 (검증 완료)

| # | 항목 | DATA_MODEL | 대조 문서 | 판정 |
|---|---|---|---|---|
| 1 | 추천 분류 6종 | :118–124 (PIN_CANDIDATE/KEEP/IMPROVE/ARCHIVE_CANDIDATE/DELETE_CANDIDATE/NEEDS_REVIEW) | PRD FR-06 :126–131 | enum 완전 일치 |
| 2 | availability 의미 | :62 PRESENT/ABSENT/UNKNOWN/NOT_APPLICABLE | PRD FR-03 :91 (수집 실패를 부재로 취급 금지) | 4값 일치, UNKNOWN이 실패-부재 구분 수용 |
| 3 | Evidence 일관성 규칙 | :85 "analysis_run_id와 repository_id가 서로 일치" | PRD FR-05 :122, ARCH §6 검증 3–4 (:221–222) | 동일 저장소·동일 실행 검증 요구와 일치 |
| 4 | Evidence 출처 필드 | :77–82 source_path, locator_json(줄 범위/JSON path), collected_at, content_hash(nullable) | PRD FR-04 :95–98 (상대 경로+줄 범위, 원본 필드+수집 시각, "가능하면" 해시) | nullable = "가능하면" 매핑 일치 |
| 5 | Evidence 노후 표시 | :83 validity_status VALID/STALE/UNAVAILABLE | PRD FR-04 :99 | 일치 |
| 6 | Evaluation 필드 매핑 | :90–100 criterion, score/grade(nullable), reasoning, confidence_label, evidence_ids_json, limitations_json | PRD FR-05 :114–120 (평가 항목/점수 또는 등급(근거 충분 시)/설명/Evidence ID 목록/신뢰도/불확실성·제한 사항) | 1:1 매핑; :102 "null은 0점 아님" ↔ FR-07 :137 |
| 7 | 점수·신뢰도 분리 | Evaluation score vs confidence_label 분리, Recommendation overall_confidence :113 | PRD FR-07 :136 | 일치 |
| 8 | UserDecision | :129–137 (recommendation_id nullable, decision_reason, created_at, append-only 권장) | PRD FR-10 :163–166 (분리/변경 사유·시각 저장), FR-06 :133 | recommendation_id nullable = AI 추천 없이도 결정 가능, 이력 보존 일치 |
| 9 | 비교 결과 엔티티 | :141–152 RepositoryRelation (4종 relation_type, similarity_score nullable, evidence_ids_json) | PRD FR-08 :142–147 | POSSIBLE_DUPLICATE는 "가능성" 표기 = 같은 언어만으로 중복 판정 금지(:147)와 정합; 비교 주장별 Evidence 연결 = evidence_ids_json |
| 10 | AnalysisRun 버전 기록 | :40–51 analyzer_version, prompt_version, evaluation_schema_version, model_identifier, commit_sha, started_at/completed_at | ARCH §7 :229–237 | model_parameters 제외 전부 일치 (누락분은 N1 — §2.2) |
| 11 | 재분석 시 이력 보존 | §4 :183 (과거 AnalysisRun·결정 이력 무조건 제거 금지) | ARCH §7 :238 (변경 시 새 AnalysisRun 생성) | 일치 |
| 12 | PromptVersion 엔티티 | :154–163 | ARCH §7 prompt_version, DEVPLAN Phase 5 작업 5 | 일치 |
| 13 | 메타데이터/시점별 사실 분리 | §1 :6, Repository vs RepositoryFact(analysis_run_id 종속) | ARCH §2 :45 (Metadata & analysis records 분리) | 일치 |
| 14 | Repository 필드 | :23 visibility PUBLIC/PRIVATE, :26 default_branch, :29 last_commit_at_remote, :35 Unique (provider, external_id) | PRD FR-01 :67–68, FR-03 :88, DEVPLAN Phase 1 완료 조건(재동기화 중복 방지) | 일치 |
| 15 | 판단 보류 | :124 NEEDS_REVIEW | PRD FR-06 :131, §5 #6 :195, ARCH §5 :191 | 일치 |
| 16 | Evidence ID 위조 방지 | §4 :181 | PRD §5 #5 :194, DEVPLAN Phase 4 작업 5(Evidence ID 발급) | 일치 |
| 17 | 토큰·개인정보 배제 | §4 :184 | PRD FR-01 :71, ARCH §10 :286–287 | 일치 |
| 18 | 관계 요약 | §3 :167–175 (Repository 1-N AnalysisRun, AnalysisRun 1-N Fact/Evidence/Evaluation, 1-0..1 Recommendation, Repository 1-N UserDecision, Run N-N Relation) | 각 엔티티 FK 정의(:42, :58, :73–74, :92, :109, :131, :144–145) | 엔티티 정의와 상호 일치 |

보조 관찰: PRD FR-08의 "의존성 비교"는 DATA_MODEL에서 TECH_STACK_SIMILARITY에 흡수(별도 엔티티 아님) — granularity 차이일 뿐 모순 아님. FR-11 명세서의 "관련 근거"는 Evidence/Recommendation 참조로 충족 가능.

### 2.2 N1 확정 확인 (알려진 항목 — 상세 수준 불일치, 모순 아님)

QA 보고서(`task_df51325007e5-qa.md` :108–111)의 N1을 전문 대조로 재확인했다:

1. **`missing_information`**: ARCH §6 LLM 출력 계약(:216)에 `missing_information`이 포함되나 DATA_MODEL Evaluation(:90–100)에 대응 필드가 없다. 최인근 수용처는 `limitations_json`(:99)으로, QA N1의 "limitations_json 수용 가능" 판정을 재확인했다. PRD FR-05 :120은 "불확실성 및 제한 사항"을 단일 항목으로 열거하므로 PRD 측에는 공백이 없고, 공백은 ARCH 출력 계약 ↔ DATA_MODEL 영속화 매핑에 존재한다.
2. **`model_parameters`**: ARCH §7(:234)이 AnalysisRun의 `model_parameters` 기록(비밀 값 제외)을 요구하나 DATA_MODEL AnalysisRun(:40–51)에 해당 필드가 없다.

처리: 두 항목 모두 **수정하지 않았다**(범위 규칙 — 설계 문서 불변). 스키마 매핑 명시(수용 vs 필드 추가)는 Phase 5 구현자 또는 제품 소유자 결정 사항으로 보고서에 남긴다.

### 2.3 신규 관찰 사항 (비차단 — 보고만, 수정 없음)

- **O-A**: AnalysisRun `status`(:43)에 enum 미지정 ↔ ARCH §8(:244–250)은 작업 상태 6종(PENDING/RUNNING/SUCCEEDED/PARTIALLY_SUCCEEDED/FAILED/CANCELLED)을 정의. N1과 같은 부문의 상세 수준 불일치 — Phase 0/3 구현 시 스키마 매핑 명시 권장.
- **O-B**: 개선 작업 명세서(FR-11 :168–175; DEVPLAN Phase 6 작업 7 :166)에 대한 엔티티가 DATA_MODEL에 없다. ARCH §2 서비스 목록에도 명세서 서비스 없음 →온디맨드 Markdown 생성(무상태) 설계로 읽힌다. 영속화가 필요해지면 엔티티 추가 결정 필요 — 제품 소유자 사안.
- **O-C**: PRD §4 :181 "작업 진행률과 실패 상태를 조회할 수 있어야 합니다" — DATA_MODEL에 진행률/단계별 상태 필드가 없다(실패 요약은 error_summary :51, 단계별 결과는 RepositoryFact/Evidence 존재로 추론 가능). 구현 계층 매핑 문제.
- **O-D**: FR-07 :138–139 신뢰도 산정 근거(근거 양·출처 품질·일관성·분석 범위)가 데이터 모델에 반영되지 않음 — confidence_label(:97)은 결과값만 저장. 산정 방식은 Phase 5/6 구현 상세이며 모순 아님.
- **O-E**: nullability 관대함 — prompt_version/model_identifier가 DATA_MODEL에서는 nullable(:46/:48)이나 ARCH §7(:231/:233)은 nullable 표기 없이 열거. SUPERSET 관계로 모순 아님(LLM 미사용 실행 허용 해석).

### 2.4 결론

하드 모순 0건. N1 확정 + 관찰 5건(O-A~O-E)을 file/line 수준으로 기록했다. 모든 불일치는 제품 소유자
결정 사항이며 이 태스크에서는 어느 설계 문서도 수정하지 않았다.

## 3. Verification (실제 실행 결과)

| # | 검증 | 결과 | 증거 |
|---|---|---|---|
| 1 | 수정 섹션 재읽기 | PASS | §7.1 :79–93 재읽기 — 결정 9건(:83–91) + lockfile(:93) + user-confirmed 2건(:84–85) 전부 존재, 기존 §7 표(:72–77) 온전 |
| 2 | 결정 키워드 grep | PASS | `Python 3\.13\.5\|Node 26 LTS\|26\.15\.1\|React Router 8\.5\.5\|user-confirmed 2026-12-21\|pip \+ venv\|npm\|ruff 0\.17\.8\|vitest\|backend/\|pytest 9\.x\|TypeScript\|pyproject\.toml\|package-lock\.json` → 전부 :83–93에서 적중 (:46은 기존 §4 스택 항목의 기존 매칭, 무변경) |
| 3 | 순수 추가 증명 | PASS | `git diff --numstat` = 16/0 (삭제 0), 단일 hunk `@@ -77,0 +78,16 @@` — 기존 줄 수정/삭제 수학적으로 불가 |
| 4 | 소유 범위 외 변경 0건 | PASS | `git status --short` = ` M docs/PROJECT_CONTEXT.md` + `?? .orca/state/reports/task_d761d8c02c36-architect.md` (본 보고서)뿐; 설계 문서 4종 path-spec status → 출력 0 |
| 5 | 말미 개행·인코딩 관례 | PASS | `tail -c 40 \| od -c` → 말미 `.json\`.\n` (trailing LF 보존, W3 규율); `tr -cd '\r' \| wc -c` = 0 (LF 파일 관례 유지 — QA N5 기록과 동일) |
| 6 | TODO/모순 스캔 | PASS | `grep -c "TODO\|Replace this starter\|Undecided\|YYYY-MM-DD\|FIXME"` = 0; §7.1 내용과 §4 lockfile 서술·§7 기존 결정 행 간 모순 없음 |

## Files

- `docs/PROJECT_CONTEXT.md`: 편집 — §7.1 부절 추가(+16/−0). 본 태스크에서 수정한 유일한 저장소 파일.
- `.orca/state/reports/task_d761d8c02c36-architect.md`: 신규 작성 — 본 보고서.

## Acceptance criteria

- [x] 결정 9건 전체가 PROJECT_CONTEXT.md에 기록되고, Node/RR 결정에 사용자 확인(2026-12-21)이 명시된다 — §7.1 :83–91 (2·3번에 "user-confirmed 2026-12-21" 명시)
- [x] lockfile 전략이 기록된다 — :93 (백엔드 pyproject.toml 고정 + 프론트엔드 package-lock.json 커밋)
- [x] DATA_MODEL 리뷰 결과(일치 항목/불일치 항목)가 보고서에 기록된다 — §2 (일치 18건, N1 확정 2건, 신규 관찰 5건)
- [x] PROJECT_CONTEXT.md에 TODO 또는 모순이 없고 기존 내용이 보존된다 — Verification #3·#6 (16/0 순수 추가, TODO 0건, §1~§7 재읽기 온전)
- [x] git status 변경분이 PROJECT_CONTEXT.md와 보고서 파일뿐이다 — Verification #4

## Risks and limitations

- 리뷰는 읽기 전용 정성 대조다(원문 file/line 근거 §2 표기). N1·관찰 사항의 "모순 아님" 판정은 QA N1의 평가 프레임(상세 수준 불일치)을 따른 것으로, 수정 여부는 전적으로 제품 소유자 결정이다.
- §1 "Current phase: ... Phase 0 has not started"(:7)는 최소 편집 범위(기존 §1~§7 보존)에 따라 **의도적으로 무수정**이다. P0-A/P0-B는 Coordinator가 디스패치한 구현 전 준비 태스크이며, Phase 0 구현 착수 시점에 §1 갱신이 필요할 수 있다 — Coordinator 참고 사항.
- §7.1 결정 2의 "실제 업그레이드 실행은 별도 태스크 P0-B" 서술은 P0-B 완료 시점에 시제 사실로 남는다 — 본 태스크는 기록만 수행하고 Node 업그레이드를 실행하지 않았다(범위 규칙).
- DESIGN 문서 4종과 .env.example 등 무관 파일은 일체 손대지 않았다. 커밋/푸시는 하지 않았다(사용자·Coordinator 결정 사안).

## Remaining work

- 제품 소유자 결정 대기(보고만 완료): N1 스키마 매핑(2건), 관찰 O-A~O-E의 반영 여부.
- 후속 구현 태스크(P0-3 onward)는 §7.1 기준선을 참조한다. P0-B(Node 26.15.1 업그레이드)는 병행 별도 태스크.
- 이 태스크의 잔여 작업 없음 — 기록·리뷰·보고 전부 완료.