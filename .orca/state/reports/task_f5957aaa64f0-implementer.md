# Phase 7-9: 문서 wave — DEVELOPMENT.md §14 insertion + evaluation 문구 정정 — Implementer Report

- Task ID: task_f5957aaa64f0
- Dispatch ID: ctx_ee931d9c4438
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

R-Z1/R-Z2/R-Z3 전부 완료했다. (1) **R-Z1**: `docs/DEVELOPMENT.md`에 §14 "Frontend Product UI
(Phase 7)"를 §13 끝과 `## 인용 출처` 사이에 **pure insertion (+387/-0, 단일 hunk)**으로
삽입했다 — H2 + H3 8개(14.1~14.8), 인용 대조표 41행, 목표 밴드 +250-400 이내(편차 없음).
모든 인용은 현재 작업 트리에 재실측했다(grep/awk NR 대조 — §14.7 표). (2) **R-Z2**: evaluation
모듈 쌍의 그룹핑 어휘 4곳을 W-12 ruling 사실(flat 서비스 순서 렌더 = ruled surface, 그룹핑은
고려 후 MVP 불필요, run당 criterion 유일성은 데이터 계층 미강제 = 관측/오너 큐)으로 정정했다
— prose-only, 코드/Literal/동작 변경 0, contract mechanical identity 재검증 통과. (3) **R-Z3**:
§4 커맨드 계약 8건 전부 최종 트리에서 재실행 — 전부 exit 0, 카운트 정확 일치(backend
731+4 / frontend 260 in 32 files). 오염 스캔(확장 범위 + 양성 대조) 3파일 0 hit — 초스캔에서
자기 유입 CJK 2건을 자체 적발 후 정정, 재스캔 클린(아래 Verification 참조). commit/push
금지 준수 — settlement는 Coordinator 영역이다.

## Files

- `docs/DEVELOPMENT.md`: §14 신규 삽입(+387/-0 — pure insertion, §1-§13 무수정). H2 :1341,
  H3 8개(:1362/:1405/:1457/:1494/:1549/:1623/:1651/:1702), 인용 대조표 41 data rows.
- `backend/app/api/routes/evaluation.py`: prose only(+7/-4) — contract 블록 순서 불릿
 (:27-30) + `list_run_evaluations` route docstring(:190-195).
- `frontend/src/api/evaluation.ts`: prose only(+7/-3) — contract 블록 순서 불릿(:16-19) +
  `listEvaluations` JSDoc(:154-161). backend와 mechanical identity(아래 참조).
- `.orca/state/reports/task_f5957aaa64f0-implementer.md`: 본 보고서(신규).

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| backend `pip install -e ".[dev]"` | PASS | exit 0 — venv 미변경(satisfied), skip precedent 불필요하고 실실행 |
| backend `ruff check .` | PASS | exit 0 — "All checks passed!" |
| backend `ruff format --check .` | PASS | exit 0 — "138 files already formatted" |
| backend `pytest` | PASS | exit 0 — **731 passed, 4 skipped, 1 warning in 26.66s** (기준선 정확 일치) |
| frontend `npm ci` | PASS | exit 0 — "found 0 vulnerabilities" |
| frontend `npm run lint` | PASS | exit 0 — oxlint clean(warning/error 출력 없음) |
| frontend `npm test` | PASS | exit 0 — **Test Files 32 passed (32) / Tests 260 passed (260)** (정확 일치) |
| frontend `npm run build` | PASS | exit 0 — `tsc -b && vite build`, 177 modules, dist 산출 |
| 인용 재실측(R-Z1) | PASS | §14.7 41행 전부 grep -n/awk NR==n 대조 — 인용 13건 표본 대조(evalpy:27-30/:190-195, evalts:16-19/:154-161/:162, models.py:71-72, reevalpy:42, detailHelpers:55-56, evalHelpers:36/:38, decHelpers:70, evView:222, erView:295, dhView:205-206, udh:90-92, urd:70/:83) 전부 본문 일치 확인 |
| contract identity 재검증 | PASS | P7-4 5모듈 방법(JSDoc " * " strip 후 byte 비교) 재실행 — evaluation 44행 IDENTICAL(py:19-64 ↔ ts:8-53, 정정 후), analysis(41L)/decision(47L)/reevaluation(34L)/settings(8L) 무변화 IDENTICAL |
| 오염 스캔(확장 범위) | PASS | `[\u4e00-\u9fff\u3040-\u30ff\u0400-\u04ff\u200b\u0e00-\u0e7f\u1e00-\u1eff]` + node 양성 대조(true) — DEVELOPMENT.md/evaluation.ts/evaluation.py/본 보고서 전부 0 hit |
| diff proof | PASS | git status 변경 = 3파일 한정; DEVELOPMENT.md +387/-0(단일 hunk @@ -1338,6 +1338,393 @@), evaluation.py +7/-4·evaluation.ts +7/-3 전부 docstring/JSDoc hunk만 — 코드/Literal 0 |
| §1-§13 무수정 | PASS | DEVELOPMENT.md deletion 0줄(numstat -0) — §14 삽입만으로 전부 설명 |

**스캔 효율 증명(자기 검속 자기정정)**: 초스캔에서 내가 §14에 유입시킨 CJK 한자 2hit를
검출했다 — §14.5 문장의 한자 U+4E0B(한국어 어미에 혼입)과 §14.8의 한자 2문자(U+89E6/U+78B0,
"건드리지 않았다"의 오입력). 즉시 한국어 순어로 교체 후 재스캔 → 3파일 0 hit. 또한 관례
일치성 점검으로 미사용 기호 1종(양방향 화살표 U+27FA — 기존 문서 0회 사용)을 한국어 표현
("조건")로 교체했다(≤는 기존 관례 9회 확인 — 유지). 인용 1건 정정: http.ts 객체 detail
경로 행번도 :81-88 → 실측 :80-87로 수정(쓰기 중 자기 검증).

## §14 구조 요약

- H2 :1341 "## 14. Frontend Product UI (Phase 7)" — 도입부(DP :177 목표, PRD :160 챗봇
  금지 계승, 화면 7·작업 7·완료 조건 4 앵커, wave 소속 선언).
- H3 8개: **14.1** API 클라이언트 계층(http.ts 5종 + string-detail 확장, 모듈 7종 +
  contract 블록 행번도, fetch 17 vs openapi 18 = /health만 미fetch, mechanical identity
  관행, opaque id passthrough, Settings 훅) / **14.2** 화면 계층(라우트 테이블, 7화면
  대조표, Page/View/Helpers 분리, StateViews, 화면별 사실) / **14.3** 데이터 계층(factory
  관행 + stubFetch/fixtures 12종, 키 설계 8그룹, enabled 게이트, exact 2키 vs prefix
  invalidation) / **14.4** P7-8 표면(필터/페이지네이션/표시 정렬 + 거부 기록/진행 상태 +
  폴링 거부 ruling/통합 4파일 7테스트 + jsdom docblock 격리/사용성 감사 23건+h4→h3) /
  **14.5** UI 고착 규율 9 bullet(보류 배지 0미표시 pin, availability 실패≠부재, 정직
  상태 3종, untrusted 렌더만, append-only structural, Flow D 표시·복사만, 422/409
  verbatim 미반영, AI 추천·사용자 결정 분리, flat 렌더 ruling + P7-9 문구 정정) /
  **14.6** 검증 명령·기준선(8건 계약, 추이 76→102→147→197→232→260, 완료 조건 :198-201
  매핑 — :198 오너 대기 정직 기록) / **14.7** 인용 대조표(41행, 전부 재실측) / **14.8**
  한계·보류(6항: :198 오너 대기, jsdom E2E 경계, 폴링 거부, 유일성 관측 오너/NC 큐,
  recommendation 연결 UX 오너 큐, NC-1 무수정 유지).
- 분량: +387행(밴드 +250-400 이내). 파일 1382 → 1769행.

## 문구 정정 전후 비교 (R-Z2 — 4곳)

| # | 위치 | Before | After |
|---|---|---|---|
| 1 | `evaluation.py:27-30` contract 불릿(한) | "…정렬 재발명 금지; 화면의 criterion 그룹핑은 P7-6 클라이언트 책임)." | "…정렬 재발명 금지; 화면은 flat 서비스 순서 렌더 ruling — W-12: criterion 그룹핑은 고려했으나 MVP에서 불필요; run당 criterion 유일성은 데이터 계층 미강제 — 관측, 오너 큐)." |
| 2 | `evaluation.py:190-195` route docstring(영) | "…ruling R-E2; the screen's criterion grouping is the P7-6 client's responsibility)." | "…ruling R-E2; the screen renders flat in service order per the W-12 ruling — criterion grouping was considered and ruled out for the MVP; per-run criterion uniqueness is not enforced by the data layer (an observation for the owner queue))." |
| 3 | `evaluation.ts:16-19` contract 불릿(한) | #1과 동일 문구(" * " prefix 제외) | #1과 동일 문구 — mechanical identity 유지 |
| 4 | `evaluation.ts:154-161` JSDoc(영) | "…the criterion grouping is the P7-6 screen's responsibility)." | "…flat service-order rendering is the ruled product surface (W-12); criterion grouping was considered and ruled out for the MVP; per-run criterion uniqueness is not enforced by the data layer — an observation for the owner queue)." |

의미 양측 동일(한=한, 영=영 쌍). 테스트 어서션 무변화(카운트 정확 일치로 증명). 행번도
이동: contract 블록 양측 44행 유지, fetch 함수 행번 evaluation.ts :162/:170/:180으로
재실측 후 인용.

## R-Z2 succession 기록 (W-12 → 이 wave)

P7-6 ruling W-12는 "그룹핑 정보 이득 없음(평가 프로필 10 criterion당 run당 평가 ≤1)"을
이유로 flat 렌더를 ruled product surface로 확정하고, contract/route docstring의 "그룹핑은
화면 책임" 어휘를 **차기 접촉 wave에서 정정**하라고 지시했다(R-Y8.2 이연). 본 wave(P7-9)가
그 접촉이다 — 4곳 정정 완료(위 표), §14.5에 ruling + R-Y8.3 유일성 관측(models.py:71-72
무제약 실측)을 문서화했다. 유일성 **강제**는 스키마 결정이 아니므로 범위 밖 — 오너/NC
큐로 남는다(§14.8).

## NC-1 큐 무변경 기록

NC-1 큐(§12 prose drift ×2 + Appendix C stale ×10 — P6-8 QA adjudicated)는 본 wave에서
**수정하지 않았다**(지시 준수). DEVELOPMENT.md diff는 §14 insertion 단일 hunk뿐이다
(deletion 0줄 = §1-§13·Appendix 전부 무접촉의 기계적 증명).

## Drift 발견 (보고서 기록만 — 수정 금지, NC 큐 후보)

1. **§13.0의 `main.py:25` 인용 stale**: P7-3이 main.py를 수정해 현재 라우터 import
   블록은 :25-33, settings alias :41, include_router 8줄 :92-99다. §13 무수정 지시
   준수 — 기록만.
2. **`schemas/evaluation.py:141-142` 제5 occurrences**: "the screen's criterion grouping
   is the P7-6 client's responsibility" 어휘가 schemas docstring에 남아 있다. 지시의
   4곳(모듈 쌍 contract/route docstring) 밖 + diff proof가 backend 변경을 evaluation.py
   로 한정 — 미수정, NC 큐 후보(차기 backend 접촉 wave에서 동일 ruling 문구 정정 대상).
3. **`evidence.ts:4-6` porting note 느슨한 행번도**: "schemas/evidence.py module
   docstring :9-50"이라 인용하나 현재 트리의 실제 ```text fence 블록은 :7-46이다
   (P7-6 작성 시점 기준 어긋남 — frontend 코드 파일이라 본 wave prose 범위 밖, NC 큐
   후보).

## Acceptance criteria

- [x] R-Z1 §14 pure insertion, 밴드 내, H2+H3, 인용 전부 재실측 — +387/-0 단일 hunk, 41행 대조표
- [x] R-Z2 4곳 문구 정정, prose-only, 양측 동일 의미 — diff hunk 전부 docstring/JSDoc, 계약 8건 green
- [x] contract mechanical identity 정정 후 재검증 — 5쌍 전수 IDENTICAL
- [x] R-Z3 커맨드 계약 8건 최종 트리 재실행 — 전부 exit 0, 731+4 / 260(32 files) 정확
- [x] §1-§13 무수정 / NC-1 무수정 / 신규 코드·테스트·의존성 0 — numstat + git status 증명
- [x] 오염 스캔(확장 범위 + 양성 대조) 3파일 + 보고서 0 hit — 초스캔 자기 유입 2건 적발·정정
- [x] commit/push 없음 — working tree 변경만(아래 git status)
- [x] 보고서 저장 + worker_done 1회

## Risks and limitations

- 행번도 drift 한계: §14 인용은 작성 시점 실측 기록이다 — 후속 wave에서 코드 이동 시
  인용 대조표 행번도는 NC 큐로 재실측 대상이다(기존 §9-§13 관행 동일).
- §14는 문서 기록이다 — 화면 동작 자체는 검증하지 않았다(검증 근거 = P7-4~P7-8 테스트
  스위트 green + 본 wave 커맨드 계약 재실행).
- 초스캔 자기 유입 CJK 2건이 §14 초안에 들어왔다가 적발·정정했다 — 보고서·문서에
  한자 혼입 위험은 스캔 없이는 실재한다는 증거다(스캔 필수 관행 유지).
- `schemas/evaluation.py:141-142` 제5 occurrences가 의도적으로 남았다(범위 관리) —
  미해결 어휘 불일치는 NC 큐 처리 전까지 문서-코드 간 표면적 긴장을 유지한다.

## Remaining work

- **P7-10 QA 게이트**(Coordinator): §14 인용 대조표 전수 재실측 + 문구 정정 4곳 리뷰 +
  커맨드 계약 독립 재실행.
- NC 큐 3건 adjudication(위 Drift 발견 1-3 + 기존 NC-1 큐).
- 오너 큐(문서화만, 본 wave 범위 밖): GITHUB_TOKEN 실데이터 검증(:198), recommendation
  연결 결정 UX(R-X1 residual), run당 criterion 유일성 스키마 결정(R-Y8.3 관측).
- settlement(Coordinator): commit/push는 금지 지시대로 내가 하지 않았다 — 변경은
  working tree에 있다(`M backend/app/api/routes/evaluation.py`, `M docs/DEVELOPMENT.md`,
  `M frontend/src/api/evaluation.ts` + 신규 보고서).

## Worker decision table

| 결정 | 근거 |
|---|---|
| 인용 대조표를 §14.7(H3 내 file:line 표)로 배치 | 지시 모호 해소: P5-6 선례의 "인용 대조표"는 문서 끝 인용 출처 표를 가리켰으나 본 task 지시는 절 내 인용 목록 기술 + diff proof("DEVELOPMENT.md 변경 = §14 insertion")가 인용 출처 표 수정을 금지 → §14 내부 표로 결정하고 여기에 기록 |
| 문서 끝 `## 인용 출처` 표 무수정(§14 인용 미등재) | diff proof의 "§14 insertion" 한정 준수 — 인용 출처 표에 행을 더하면 insertion이 아님 |
| `pip install -e ".[dev]"` 실실행(skip precedent 미사용) | precedent는 허용됐으나 실실행이 계약에 더 충실 — exit 0 확인 완료 |
| §14.6에 pytest 실행 시간 초 단위 미기재(건수만) | 시간은 실행마다 변하는 비규율 값 — 건수 일치(731+4/260/32)가 계약 규율, 공식 실행 시간(26.66s)은 본 보고서에 기록 |
| §14 분량 +387행 | 밴드(+250-400) 이내 상단 — 편차 기록 대상 아님, 인용 41행 표가 행수를 소모 |
| 초스캔 적발 CJK 2건을 보고서에 code point로만 기재 | 보고서 자체의 오염 스캔 0 hit 유지 — 위반 문자를 재인용하면 보고서가 오염됨 |