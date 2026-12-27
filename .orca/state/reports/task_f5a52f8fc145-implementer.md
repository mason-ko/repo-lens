# Phase 3-5: 문서 — DEVELOPMENT.md 정적 분석 엔진 절 + 인용 대조표 (docs) — Implementer Report

- Task ID: task_f5a52f8fc145
- Dispatch ID: ctx_8524251e1934
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

`docs/DEVELOPMENT.md`에 §10 "정적 분석 엔진 (Phase 3)" 절을 pure insertion으로 추가하고(기존 내용
무수정 — 삭제 라인 0건), 말미 §인용 출처 표에 P3-1/P3-2/P3-3/P3-3.1/P3-4 보고서 5행 + 관련 커밋
해시(b916bb1/300fcb1/070a58a/c69c677/3ad28b7)를 추가했다. §10은 태스크 내용 계약 9항목
(아키텍처 개요 / ScanResult shape + FactCandidate 계약 / availability·status 매핑 표 / 한도 표 /
언어 지원 범위 / git 이력 수집 계약 / 5 fixture 검증 요약 + 완료 조건 :102-105 매핑 / 제약·이월 /
테스트 전략)을 §9 구조·톤 미러로 작성했다. **코드 변경 없음** — 수정 파일은 `docs/DEVELOPMENT.md`
1건뿐이며 `README.md`는 조건부 판단에 따라 무수정(워커 결정 1). §10의 모든 수치·상수는 보고서
실측 + 코드 권위 모듈 경로로 자체 재검증했다(지어낸 수치 0건 — §Verification 수치 대조 표).
commit/push 없음(금지 준수), worker_done 정확히 1회.

## Files

- `docs/DEVELOPMENT.md`: 수정(+154/-0, pure insertion) — 2건 편집:
  - §10 절 신규 insertion(기존 §9 말미와 `## 인용 출처` 사이 — `docs/DEVELOPMENT.md:401-548`):
    도입부(사용자 진입점 없음 + 전제 + 출처 고지) / 아키텍처 개요(스캐너→탐지기 5종→오케스트레이션
    →영속화 데이터 흐름 + 도메인/인프라/애플리케이션 계층 위치) / ScanResult 출력 shape 요약 /
    FactCandidate 계약 / availability·status 매핑 표(6행) + UNKNOWN 미강등 고지 / 한도 표(6상수 +
    권위 모듈 경로줄) + 한도 의미·제외 16종·symlink 미추적 / 언어 지원 범위(baseline 4종 + 존재-only
    7종 + 매핑 19종 + GITHUB_TOKEN 대기) / git 이력 수집 계약(읽기 전용 명령 + runner UTF-8 +
    40-hex + 빈 저장소 + detached HEAD) / 5 fixture 검증 요약 표 + 완료 조건 :102-105 매핑 /
    제약·이월 6건 / 테스트 전략 요약.
  - §인용 출처 표 행 5건 추가(P2-3 행 뒤, 인프라 행 앞 — 시간순 관례 유지): P3-1(task_7e86d493e09e,
    `b916bb1`) / P3-2(task_f357fa26174f, `300fcb1`) / P3-3(task_c0fa82fbce0f, `070a58a`) /
    P3-3.1(task_129504cbb97d, `c69c677`) / P3-4(task_675ed3267767, `3ad28b7`). 기존 행 무수정.
- `README.md`: **무수정**(조건부 판단 — 워커 결정 1: Phase 3 신규 API 엔드포인트·UI 없음, 사용자
  도달 가능 진입점 부재).
- 무접촉 경로 일체 미접촉(`git status --short`상 변경은 위 1건뿐 — `docs/PRD.md`,
  `docs/ARCHITECTURE.md`, `docs/DATA_MODEL.md`, `docs/DEVELOPMENT_PLAN.md`,
  `docs/PROJECT_CONTEXT.md`, `backend/**`, `frontend/**`, `.env*` 무접촉 증명).
- `.orca/state/reports/task_f5a52f8fc145-implementer.md`: 본 보고서.

## Verification (문서 전용 — 코드 커맨드 계약 불요, 전부 실측)

| Command/check | Result | Evidence |
|---|---|---|
| `git status --short` owned 2파일 외 변경 0 | PASS | 수정 추적 파일 `docs/DEVELOPMENT.md`(M) 1건뿐 — README.md 포함 무접촉 파일 전무 |
| `git diff --stat` | PASS | `docs/DEVELOPMENT.md | 154 insertions(+)`, 1 file changed — 삭제 0 |
| pure insertion 증명(기존 내용 삭제 라인 0건) | PASS | `git diff --unified=0` 삭제 라인 카운트 **0**(대조표 행 추가는 기존 행 사이의 순수 삽입 — 기존 행 무수정) |
| 인용 대조표 행 수 전/후 | PASS | **17행 → 22행(+5)** — 표 구조(헤더 `| 출처 | 용도 |` + 구분행) 유지, 기존 17행 전문 무수정 |
| 헤더 구조 보존(##/### 헤더 수 대조) | PASS | H1 1→1, H2 **10→11**(신규 `## 10. 정적 분석 엔진 (Phase 3)` 1건 추가분), H3 0→0 — 기존 10개 H2 전부 내용 무수정(`## 10`이 §9 뒤에 삽입되어 `## 인용 출처`의 행만 401→550으로 내려갔고 §1–§9 헤더 행은 불변) |
| 수치 전수 대조 — 상수 6건 | PASS | `MAX_FILES=10_000`(scanner.py:43), `MAX_CONTENT_BYTES=1MiB`(:48), `NUL_SNIFF_BYTES=8KiB`(:51), `MAX_DEPENDENCIES_LISTED=500`(manifests.py:62), `GIT_RECENT_COMMITS_LIMIT=20`(git_history.py:90), `GIT_HISTORY_TIMEOUT_SECONDS=30`(git_history.py:87) — 코드 실측 및 행 번호 확인 |
| 수치 전수 대조 — 카운트·어휘 | PASS | 제외 디렉토리 16종(scanner.py frozenset 16항 실측), 언어 매핑 19종(languages.py 19항 실측), MANIFEST_DEFINITIONS baseline 4+존재-only 7=11(manifests.py 11항 실측), category 9종 중 6종 사용(P3-3 결정 1 + §7.4 결정 7), `_SHA_40_HEX`(git_history.py:103), runner UTF-8 kwargs(runner.py:146-147), 테스트 카운트 P3-1 21/P3-2 52(49+3 skip)/P3-3 120/P3-3.1 3/P3-4 23(18+5), 전역 `409 passed, 4 skipped`(P3-4 실측), fixture 수치(pyproject 3/requirements 2/deps 2·devDeps 1·peer {}·git 커밋 3·빈 저장소 파일 2) — 전부 보고서 원문과 일치, **지어낸 수치 0건** |
| 커밋 해시 대조 | PASS | `git log --oneline`: b916bb1(P3-1)/300fcb1(P3-2)/070a58a(P3-3)/c69c677(P3-3.1)/3ad28b7(P3-4) — 태스크 지정 5해지와 1:1 일치 |
| 완료 조건 행 번호 대조 | PASS | `docs/DEVELOPMENT_PLAN.md`:102-105 원문 인용 일치(:102 5개 저장소 분석/:103 원본 대조/:104 UNKNOWN·ABSENT 구분/:105 대용량·특수 파일 실패 처리) |
| 오염 스캔(비한자 텍스트 혼입 0건) | PASS | added 153행(+수정분) 유니코드 스캔(UTF-8 명시 디코드): ASCII + Hangul + 기호 6종(§ U+00A7, · U+00B7, – U+2013, — U+2014, → U+2192, ≠ U+2260)뿐 — CJK 한자/가나/키릴 **0건**. §/·/–/—/→는 기존 문서 관례(각 88/53/3/102/35회 사용), ≠는 P3-3 보고서 원문 인용("GitNotFoundError ≠ ABSENT") — 기호 한정 규칙 충족 |
| 시크릿/무관 변경 inspect | PASS | 변경분은 문서 텍스트뿐; 토큰·시크릿 없음, 무관 코드 파일 0 |

비고: 오염 스캔 중 파이프 표준입력의 로케일(cp949) 디코딩으로 인한 오탐(CJK/키릴 위장) 1회를
발견해 UTF-8 명시 디코드로 재실행해 위 결과를 확정했다(초기 스캔 무효 — 파일 내용 무결).

## Acceptance criteria

- [x] §10 절 내용 계약 9항목 전부 작성(각 항목 권위 = 워커 보고서 실측) — §Files, §Verification 수치 대조
- [x] pure insertion(기존 절·행 무수정, 삭제 라인 0건) — §Verification
- [x] 인용 대조표 행 5건 추가(P3-1~P3-4 보고서 + 커밋 해시 5건), 기존 행 수 유지(17→22) — §Verification
- [x] 헤더 구조 보존(H2 10→11 = 신규 절 헤더 추가분) — §Verification
- [x] owned 2파일 외 변경 0(코드 트리 무접촉 증명) — `git status --short`
- [x] README 조건부 판단 기록(무수정 — 진입점 부재) — 워커 결정 1
- [x] 수치 전수 대조(지어낸 수치 0건) + 오염 스캔(비한자 혼입 0건) — §Verification
- [x] ARCHITECTURE/DATA_MODEL 충돌 발견 시 무수정·보고서 기록 — 충돌 발견 없음(§Risks 참조)
- [x] commit/push 없음(금지 준수), 보고서 작성, worker_done 정확히 1회

## Worker 결정 기록 (스펙 미기재/해석 항목 — smallest reasonable choice, 이의 시 Coordinator 조정 가능)

1. **README.md 무수정(조건부 판단)**: 태스크가 "사용자 도달 경로를 발견하면 추가, 없으면 무수정"을
   요구했다. 조사 결과 Phase 3는 신규 API 엔드포인트·UI가 없다(§7.4 결정 1 — 트리거 API/UI는
   Phase 7 이월, P3-4 보고서 "신규 API 엔드포인트 없음" 확인) → quickstart 항목(README:57-76의
   Phase 1/2 항목 7·8)과 대응하는 사용자 진입점이 존재하지 않아 추가 불요. 근거: §7.4 결정 1 +
   P3-4 보고서 Summary/Remaining work.
2. **"PROJECT_CONTEXT specials 참조" 해석**: 태스크 항목 5의 "specials"는 PROJECT_CONTEXT에 동명의
   절이 없어(§6 "Project-specific references"는 생태계 note 미기재), GITHUB_TOKEN 대기 note의
   유일한 기록 지점인 **§7.4 결정 2**로 해석했다 — §10 언어 지원 범위 블록은 §7.4 결정 2를 직접
   인용한다("cannot run yet (GITHUB_TOKEN pending)" + "revisable when real repos appear").
3. **도입부 완료 조건 참조 범위 수정**: 초안에서 ":102-106 매핑은 5 fixture 검증 요약 참조"로
   작성했으나, 매핑 블록은 태스크 계약대로 :102-105만 다루므로 도입부를 ":102-105는 fixture
   요약, :106은 테스트 전략 요약"의 정확 참조로 수정했다(:106 "단위 테스트 및 통합 테스트 통과"는
   테스트 전략 블록의 409+4 실측이 충족).
4. **대조표 행 삽입 위치**: 기존 표가 시간순(P0→P1→P2) + 말미 인프라 행 관례이므로 P3 5행은
   P2-3 행 뒤·인프라 행 앞에 삽입했다(기존 행 순서·내용 무변동).
5. **≠ 기호 1회 사용**: P3-3 보고서 acceptance 원문("GitNotFoundError ≠ ABSENT")의 직접 인용 —
   오염 규칙은 "한국어/영어/기호만"이므로 기호로 충족(문서 신규 기호지만 동일 범주).
6. **P3-3.1 보고서 식별**: 태스크 선행 읽기 목록은 4건(P3-1/P3-2/P3-3/P3-4)이지만 대조표는
   5건(P3-3.1 포함)을 요구 — P3-3.1 보고서를 `.orca/state/reports/task_129504cbb97d-implementer.md`
   에서 확인·읽었다(commit c69c677 내용과 대조). §10 git 이력 계약의 runner UTF-8 사실은 이
   보고서가 권위다.
7. **fixture 5 행의 total_files 카운트 미인용**: P3-4 보고서의 `size.total_files=={count:4}`는
   스캔 수준 파일 경로 열거(big.txt/payload.dat/한글.txt/level1/level2/level3/inner.txt = 파일
   4건)와 정합하나 대조표 행이 길어져 무모호 항목(oversized_count·binary_count·유니코드 보존)만
   인용했다 — 인용 누락이 아닌 행 압축이다.

## Risks and limitations

- **ARCHITECTURE/DATA_MODEL 충돌 검사 결과**: 충돌 없음 — §10의 계층 서술(도메인/인프라/
  애플리케이션)은 ARCHITECTURE.md 폴더 레이아웃과, status/category/availability 서술은 §7.4
  결정(3/6/7) 및 P3-1 모델 상수와 일치. DATA_MODEL §2 필드(commit_sha nullable 포함)는 §7.4
  결정 11 ruling과 정합 — 수정 불요(무접촉 유지).
- **행 번호 의존**: §10 한도 표의 권위 모듈 경로줄(:43/:48/:51/:62/:87/:90/:103,
  runner.py:146-147)은 작성 시점 코드 실측이다 — 후속 코드 변경 시 행 번호가 어긋날 수 있다
  (기존 §9의 `repository_clone.py:285` 등 행 번호 인용 관례와 동일 한계).
- **공유 워크트리**: 본 태스크는 문서 전용이나 다른 워커의 병행 변경이 있으면 `git status`
  근거가 시점 의존적이다 — settlement 시점 상태는 Coordinator 확인 범위(P3-1~P3-4와 동일 단서).
- PROJECT_CONTEXT 7.4 기록 항목(P3-3/P3-4 worker 결정의 PROJECT_CONTEXT 반영 여부)은 Coordinator
  판단 사안이다 — 본 태스크는 PROJECT_CONTEXT 무접촉(§7.4 참조만)을 지켰다.

## Remaining work

- Coordinator: commit/push(워커 금지 범위); §10 행 번호 인용의 관례 수락 여부; PROJECT_CONTEXT
  기록 판단(P3-3 source_type 매핑 규칙·존재-only 생태계 범위, P3-4 status 매핑 해석 등).
- Phase 3-6 QA 게이트: 본 문서 변경의 QA 검토(소유 범위·pure insertion·수치 대조는 위
  §Verification에 1차 증명 완료).
- 본 태스크의 잔여 작업 없음 — 문서 작성·검증·보고 전부 완료.