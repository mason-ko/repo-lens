# Phase 4-5: 문서 — DEVELOPMENT.md §11 "Evidence Engine (Phase 4)" (docs) — Implementer Report

- Task ID: task_dd846654e9ec
- Dispatch ID: ctx_29d8764127ea
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

`docs/DEVELOPMENT.md`에 **§11 "Evidence Engine (Phase 4)"** 섹션을 추가하고 인용 대조표에
P4 보고서 4행을 삽입했다 — P3-5 §10 선례(commit `ef8b74e`, +154/-0 pure insertion)를 미러한
**pure insertion +228/-0**(삭제 0행, §1–10 무수정, diff hunk 2건: §11 삽입 + 대조표 4행).
§11 구조: H2 헤더 + overview 단락(Phase 4 목적·완료 조건 :123-127 요약·전제·출처) +
디자인 계약이 명시한 4개 H3 하위 섹션(11.1 Evidence 도메인 모델 / 11.2 근거 발급 /
11.3 조회·유효성 검사 API / 11.4 완료 조건 검증) + §10 관행을 미러한 bold-lead 닫는 블록
(테스트 전략 요약·제약 및 이월 5건). 인용 대조표는 22행 → **26행**(P4-1~P4-4, task ID +
commit hash 내장 형식 — P3 행 형식 미러). 문서화 수치 전부 실측: 상수 행번호(HEAD
`d0b9dd9` 기준 grep/sed/Read 확인), 테스트 건수(22+18+33+7=80, 전역 `489 passed, 4 skipped`
— 보고서 §Verification 실측 인용), commit hash(`git log` 확인), 오염 scan 0건. 커밋/푸시
없음(금지 준수). pytest/vitest 없음(문서 전용 태스크 — 코드 변경 0).

## Files

- `docs/DEVELOPMENT.md`: 수정(+228/−0 pure insertion) — 2개 삽입 지점: ① §10 끝(:548)과
  `## 인용 출처` 사이에 §11 블록(:550-773, 섹션 본문 223줄 + 빈행), ② 인용 대조표의 P3-4
  행과 ci.yml 행 사이에 P4 보고서 4행(:797-800). 기존 §1–10 내용·행 순서·라인엔딩(LF)
  무변경(git diff 삭제행 0으로 증명).
- `.orca/state/reports/task_dd846654e9ec-implementer.md`: 본 보고서(태스크 Report 절이
  지정한 산출물 경로 — `.orca/**` 무접촉 목록과 Report 절 지시 간 관계는 아래 Worker 결정 9).
- 무접촉 경로 일체 미수정(`git status`로 확인): `backend/**`, `frontend/**`,
  `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/DATA_MODEL.md`, `docs/DEVELOPMENT_PLAN.md`,
  `docs/PROJECT_CONTEXT.md`, `.env*` — 전부 읽기(인용 출처)만 수행. `.orca/state/CURRENT_TASK.md`
  의 변경은 Orca 런타임 상태(디스패치 시스템 갱신 — P4-4 보고서와 동일 관행, 내 편집 아님).

## §11 구조 요약 (디자인 계약 대조)

| 계약 항목 | 구현 |
|---|---|
| 1. 섹션 헤더 H2 | `## 11. Evidence Engine (Phase 4)` — H2 개수 11→12 (`grep -c '^## '` = 12; H3는 `^## ` 패턴 무매치) |
| 2. overview 단락 | Phase 4 목적(DEVELOPMENT_PLAN :111 인용) + 완료 조건 4건(:123-127 원문 요약) + 사용자 도달 가능 API 2종 명시(lookup·validate — 결정 10(:159)) + 분석 트리거 이월(§7.4 결정 1 계승) + 전제(§2–§3/§8–§9/§10) + 출처 열거(§10 선례 문법 미러) |
| 3. 하위 섹션 H3 4종 | 11.1(12필드 계약: source_type 5종/validity 3종/category 어휘 공유/content_hash·excerpt·locator 규율 + 일관성·ID·append-only + 영속화 헬퍼 4종·migration `ad7dcf45b38f`), 11.2(진입점·오케스트레이션 통합 + 5 source_type 매핑표 7행 + coverage 규칙 + content/excerpt 규율 + cap·격리 + GIT_HISTORY locator 조정), 11.3(lookup: run 스코프·필터·페이지네이션·404/422·envelope/count + validate: lifecycle 3분류·write 전이·reason 어휘·보안 규율 + curl 예시 2건), 11.4(P4-4 테스트 7건 + 완료 조건 4건 대조표(:124-127) + locator 검증 + 테스트 전략 요약 + 제약·이월 5건) |
| 4. 인용 대조표 갱신 | P4-1 `task_6199f2abfc6c`/`2061626`, P4-2 `task_d20d76f349c9`/`cb21592`, P4-3 `task_e106929f34f6`/`cb21592`, P4-4 `task_17eb999dd15a`/`37112c0` 4행 추가(22→26행) — P3-5가 P3 행을 P2 행 뒤·ci.yml 행 앞에 삽입한 것과 동일 지점·동일 형식 |
| 5. H2 수치 갱신 | 문서에 H2 개수 기술문이 **존재하지 않음** 확인(§10 선례 검증: P3-5 diff `ef8b74e`는 헤더·개수 문구 무접촉, +154/-0 pure insertion) — 미러 대상 없음, 새 기술문 발명 금지(Worker 결정 2). 명령 계약 #1 grep이 11→12를 증명 |

분량: §11 본문 223줄(삽입 총 228줄 = 본문 + 대조표 4행) vs §10 선례 본문 148줄(삽입 총
154줄 = 본문 + 빈행 + 대조표 5행) — 디자인 계약의 콘텐츠
목록(매핑표·API 계약·완료 조건 대조표·제약)이 Phase 3(API 없음)보다 표면적이 넓어 계약
완전성을 우선했다(Worker 결정 5 — Coordinator가 엄격 분량 미러를 요구하면 축약 가능).

## Verification (문서 전용 태스크 — 명령 계약 3건 + 추가 실측)

| Command/check (cwd 저장소 루트) | Result | Evidence |
|---|---|---|
| 명령 계약 #1: `grep -c '^## ' docs/DEVELOPMENT.md` | PASS | `12` — 11→12 확인(H2: §1–§11 + 인용 출처; `### 11.x`는 패턴 무매치) |
| 명령 계약 #2: `git diff --stat docs/DEVELOPMENT.md` | PASS | `228 insertions(+)`, 삭제 0 — pure insertion(§10 선례 +154/-0과 동일 성격) |
| 명령 계약 #3: 오염 scan `grep -P '[\x{4e00}-\x{9fff}\x{3040}-\x{30ff}\x{0400}-\x{04ff}\x{200b}\x{0e00}-\x{0e7f}]' docs/DEVELOPMENT.md` | PASS | **0건**(exit 1). 비고: Git Bash 기본 로케일은 `-P` 거부("supports only unibyte and UTF-8 locales") → `LC_ALL=C.UTF-8` 강제 실행으로 계약 명령 그대로 통과; ripgrep 동일 유니코드 범위 교차 확인도 "No matches found" |
| 기존 섹션 무수정: `git diff docs/DEVELOPMENT.md \| grep -c '^-[^-]'` | PASS | `0` — 삭제행 0(§1–10 무수정); diff hunk 2건만: `@@ -547,6 +547,230 @@`(§11) + `@@ -570,6 +794,10 @@`(대조표 4행) |
| 인용 대조표 행 수 | PASS | 데이터 26행(기존 22 + P4 4) — `awk '/^## 인용 출처/,0' \| grep -c '^| '` = 27(헤더 1 + 데이터 26) |
| commit hash 실측: `git log --oneline` | PASS | P4-1 `2061626`, P4-2+P4-3 `cb21592`(합본 커밋 "Phase 4-2 + 4-3"), P4-4 `37112c0` — 태스크 표 기재와 전부 일치; P3-5 선례 `ef8b74e`도 확인 |
| 상수 행번호 실측(인용 대조 — HEAD `d0b9dd9` 기준) | PASS | grep/Read로 전부 확인: `FACT_CATEGORIES` 9종 `analysis/models.py:48`; `EVIDENCE_SOURCE_TYPES` `evidence/models.py:47`; `EVIDENCE_VALIDITY_STATUSES` `:58`; `EVIDENCE_EXCERPT_MAX_BYTES=2048` `:64`; `validate_locator` `:103`; index `:160-166`; `EVIDENCE_MAX_PER_RUN=500` `evidence_issuance.py:152`; `FILE_SAMPLE_LIMIT=20` `:157`; `GIT_SUBJECT_MAX_CHARS=100` `:160`; `TRUNCATION_MARK` `:164`; `GITHUB_METADATA_CATEGORY` `:169`; `_issue_git_fact` `:560`·locator `:597`; 진입점 `:674`; orchestration 호출 `analysis_orchestration.py:485`; `evidence_persistence.py:68/124/143/148`; `evidence_service.py:139/144/297/391/436`·reason `:149-169`; `routes/evidence.py:63-65/108/140`; `schemas/evidence.py:103/138`; `main.py:25/78` |
| 문서 인용 행번호 실측 | PASS | `DATA_MODEL.md` :68-85(Evidence 12필드 :72-83, :76 source_type, :83 validity, :85 일관성, :181 ID 금지)·`DEVELOPMENT_PLAN.md` :111/:113-121/:123-127·`PROJECT_CONTEXT.md` §7.5 결정 1-11 = :150-160(인용한 결정 2/3/4/5/6/7/8/9/10 = :151-:159)·`ARCHITECTURE.md:149`("Facts + Evidence Persistence") 전부 Read/sed로 확인 |
| 테스트 수치 출처 | PASS | 보고서 §Verification 실측 그대로 인용: 신규 22(P4-1)+18(P4-2)+33(P4-3)+7(P4-4)=**80건**, 전역 `489 passed, 4 skipped`(P4-4 실측), 기준선 409+4(§10 인용과 동일); `test_evidence_coverage.py` 843줄 `wc -l` 실측 일치 |
| migration head 실측 | PASS | `alembic/versions/` 나열: `ad7dcf45b38f`(evidence)가 최신 — P4-2/3/4 신규 migration 없음, head 유지 확인(P4-1 보고서의 `current` = `ad7dcf45b38f` 관측과 정합) |
| §11 읽기검증(오탈자·한영 혼입·사실 대조) | PASS | 삽입분 전체 Read 재검토 — 인용문 4건(DEVELOPMENT_PLAN :124-127 원문), 상수명, 행번호, 어휘 suffix(`; path rejected as unsafe` 등) 전부 소스와 대조 완료 |
| 소유 범위 `git status --short` | PASS | 내 변경: `docs/DEVELOPMENT.md`(M) + 본 보고서. 무접촉 경로 변경 0건(`CURRENT_TASK.md`는 Orca 런타임 — 위 Files 참조) |
| pytest/ruff | NOT RUN | 문서 전용 태스크(코드 변경 0) — 태스크 Tests 절이 수동 검증(행번호·해시·오염 scan·무수정 확인)을 계약으로 지정, 전부 수행 |

## Acceptance criteria

- [x] §11 추가 — 디자인 계약 구조 그대로(H2 + overview + H3 4종 + 대조표 + 수치 갱신 항목 처리)
- [x] 인용 대조표 갱신 — P4 task ID 4건 + commit hash 4건, 22→26행, P3-5 행 형식 미러
- [x] H2 개수 11→12 실측(기술문 부재 확인 — Worker 결정 2)
- [x] pure insertion +228/-0, §1–10 삭제 0행, 무관 변경 0
- [x] 오염 scan 0건(명령 계약 #3 — locale 강제 실행 + ripgrep 교차 확인)
- [x] 수치 조작 금지 — 상수·행번호·테스트 건수·commit hash 전부 실측(위 Verification 표)
- [x] owned path 외 무접촉(`backend/**`·`frontend/**`·타 문서·`.env*`·`.orca/**` — 보고서 예외는 Worker 결정 9)
- [x] 보고서 작성, commit/push 없음, `worker_done` 정확히 1회(본 보고서 제출과 함께 전송)

## Risks and limitations

- **행번호 드리프트 가능**: 인용한 코드 행번호는 현재 커밋(`d0b9dd9`) 기준 실측이다 —
  이후 코드 편집 시 드리프트한다(§10의 동일 한계 — 이 문서의 인용 스타일 고유). 상수명은
  행번호와 함께 인용돼 있어 grep 복원이 가능하다.
- **분량 편차**: §11 본문 223줄 vs §10 선례 148줄 — 계약 콘텐츠 목록상 불가피
  (Worker 결정 5). Coordinator가 엄격 미러를 요구하면 제약 bullet·curl 예시 등부터 축약 가능.
- **테스트 수치는 보고서 인용**: 80건/489+4는 P4 보고서 §Verification 실측을 그대로 인용한
  것이며 본 태스크에서 스위트 재실행하지 않았다(문서 전용, 코드 변경 0 — 재실행은
  Settlement/QA 관행). P4-2/P4-4가 기록한 공유 체크아웃 Settlement 재실행 권고는 유효하다.
- **P4-3 보고서의 "14개 고정 상수" 표기**: 실측 `^_REASON_` 카운트는 13이다
  (evidence_service.py:149-169). 본 문서는 개수 대신 행 범위만 인용해 불일치를 전파하지
  않았다(Worker 결정 6 — Coordinator 참조 가치: 보고서-코드 경미 불일치).
- **GITHUB_METADATA category ruling 대기**(계승): §11.4 제약에 문서화 — metadata 행의
  `"structure"` 버킷 배정은 P4-2 Worker 결정 1대로 기록했고 전용 ruling은 Coordinator 판단 대기.

## Remaining work

- Coordinator: Worker 결정 1-9 수락/조정(특히 결정 1 H3 vs §10 bold-lead 관행, 결정 5 분량),
  GITHUB_METADATA category ruling(P4-2/P4-4에서 계승된 최우선 플래그), Settlement 시 전역
  스위트 재실행(관행).
- P4-6 QA gate: Phase 4 완료 조건 4건 통합 검증은 P4-4에서 완료 — QA는 본 보고서 검증 표
  재실행으로 게이트 가능.
- 본 태스크의 잔여 작업 없음 — 문서화·검증·보고 전부 완료(커밋은 금지 사항이라 미실행).

## Worker 결정 기록 (스펙 미기재/모호 항목 — smallest reasonable choice, 이의 시 Coordinator 조정)

1. **H3 하위 섹션 vs §10 bold-lead 관행**: 디자인 계약은 "H3 레벨, §10 관행 미러"라 했으나
   §10 실물은 bold 단락 lead다(문서 전체에 H3 없음 — 확인). 계약의 명시 헤더 목록
   (`### 11.1`~`### 11.4` + 제목 원문)을 구체 지시로 우선해 H3 4종을 사용하고, 하위 섹션
   밖의 주제(테스트 전략 요약·제약 및 이월)는 §10 관행대로 bold-lead로 유지했다.
   이의 시 헤더 4줄을 bold-lead로 변환하는 수준이다.
2. **H2 수치 갱신 항목**: 문서 어디에도 H2 개수 기술문이 없고 P3-5 선례 diff(+154/-0)가
   개수 문구를 건드린 적이 없다 — "§10 선례 확인" 결과가 미러 대상 부재이다. 임의 개수
   기술문 발명(새 관행 창설) 대신 명령 계약 #1의 grep 실측(11→12)으로 대체 충족을 기록했다.
3. **"인용 대조표 열 추가" 해석**: 태스크 문구는 "열 추가"지만 제시한 행 수 계산(22행 →
   26행 내외)과 P4 항목 4건, P3-5 선례(행 5건 추가 — 열 변경 없음)는 **행 추가**를 가리킨다.
   기존 행 형식(출처 열에 task ID + commit hash 내장) 그대로 4행을 삽입했다. 문자 그대로의
   열 추가는 행 수 계산과 선례에 모두 모순된다.
4. **필수 읽기 ":123-127(완료 조건)" 출처**: 완료 조건 :123-127은 `DEVELOPMENT_PLAN.md`에
   있다(DATA_MODEL :123-127은 Recommendation 분류 목록 — 무관). §10의 "DEVELOPMENT_PLAN
   Phase 3 완료 조건 :102-105" 인용 형식 미러로 `docs/DEVELOPMENT_PLAN.md` :123-127로 인용했다.
5. **분량(223줄 vs 선례 148줄)**: 계약 콘텐츠 목록(5 source_type 매핑표, API 계약 2종,
   완료 조건 대조표, 테스트 수치, 제약 5건)을 148줄에 맞추면 계약 항목 삭제가 필요하다 —
   계약 완전성을 우선하고 편차를 보고했다.
6. **reason 어휘 개수 미인용**: P4-3 보고서 "14개 고정 상수" vs 실측 13개(`^_REASON_`) —
   문서에는 개수 대신 행 범위(evidence_service.py:149-169)만 인용한다.
7. **curl 예시 2건 포함**: 디자인 계약은 요구하지 않으나 §8/§9가 사용자 도달 가능 조작에
   curl 예시가 있고, 이 문서의 선언된 목적("로컬에서 실행하고 검증까지 재현")이며
   Phase 4가 첫 API Phase이다 — 11.3에 간결하게 포함했다. 이의 시 삭제 가능(6줄).
8. **`GIT_RECENT_COMMITS_LIMIT`는 §10 한도 표 cross-reference로 인용**: 행번호 중복 인용
   (git_history.py:90)을 피하고 드리프트 노출을 줄인다 — §10이 이미 권위 행번호를 고정.
9. **보고서 경로와 `.orca/**` 무접촉 목록의 관계**: 태스크 Report 절이
   `.orca/state/reports/<task-id>-implementer.md` 저지를 명시적으로 지시했다 — 무접촉
   목록은 오케스트레이션 상태·코드 변경 금지로 읽고, P0-3~P4-4 전 워커가 동일 경로에
   보고서를 작성한 관행대로 산출물을 작성했다(`CURRENT_TASK.md` 무접촉 유지).