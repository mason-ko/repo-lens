# Phase 5-6: DEVELOPMENT.md §12 문서화 (LLM Adapter 및 Evaluation) — Implementer Report

- Task ID: task_3fb47f45fb3a
- Dispatch ID: ctx_7a491a9f26dc
- Report outcome: SUCCEEDED
- Date: 2026-12-27

## Summary

`docs/DEVELOPMENT.md`에 **§12 "LLM Adapter 및 Evaluation (Phase 5)"** 섹션을 추가하고 인용
대조표에 Phase 5 행 7건을 삽입했다 — P4-5 §11 선례(commit `c8aed06`, +228/-0 pure
insertion)를 미러한 **+262/-0 pure insertion**(삭제 0행, §1–11 무수정, diff hunk 2건:
§12 삽입 +255행 + 대조표 행 +7행). §12 구조: H2 헤더 + overview 단락(Phase 5 목표 :132
인용·API 진입점 없음·완료 조건 6건 :147-152 요약·전제·출처) + 디자인 계약 권장 골격의
H3 4종(12.1 개요·파이프라인 / 12.2 설정 / 12.3 검증 명령 / 12.4 한계·보류). 인용 대조표는
데이터 26행 → **33행**(P5-1~P5-5 보고서 5행 + config.py :34-39 1행 + DEVELOPMENT_PLAN
Phase 5(:129-152) 1행 — 계약이 명시한 "새로 인용하는 원천" 2건 포함). 문서화 수치 전부
실측: pytest 전체 스위트를 이 태스크에서 직접 실행해 `593 passed, 4 skipped`를 관측
(기준선 유지 확인), Phase 5 테스트 7파일 104건 일괄+파일별 collect 관측, config.py 기본값
5종 직접 읽기, 행번호 전부 실제 파일 기준(HEAD `1efbfd6`), commit hash 5건 `git log`
확인, 오염 스캔 0건(양성/음성 대조 포함). 커밋/푸시 없음(금지 준수).

## Files

- `docs/DEVELOPMENT.md`: 수정(+262/−0 pure insertion) — 2개 삽입 지점: ① §11 끝(:772)의
  빈행(:773)과 `## 인용 출처` 사이에 §12 블록(:774-1028 — 헤더+overview+H3 4종+닫는 빈행
  255행), ② 인용 대조표의 P4-4 행(:1055)과 ci.yml 행(:1063) 사이에 Phase 5 행 7건
  (:1056-1062). 기존 §1–11 내용·행 순서·라인엔딩(LF)·파일 끝(트레일링 newline 없음)
  무변경(git diff 삭제행 0 + `git diff --check` exit 0 + xxd 스팟체크로 증명).
- `.orca/state/reports/task_3fb47f45fb3a-implementer.md`: 본 보고서(태스크 Report 절이
  지정한 산출물 경로 — `.orca/**` 무접촉 목록과의 관계는 Worker 결정 9).
- 무접촉 경로 일체 미수정(`git status --short`로 확인): `backend/**`, `frontend/**`,
  `docs/`의 다른 파일, `.env*` — 전부 읽기(인용 출처)만 수행.
  `.orca/state/CURRENT_TASK.md`의 변경은 Orca 런타임 상태(디스패치 시스템 갱신 — P5-1~
  P5-5·P4-5 보고서와 동일 관행, 내 편집 아님).

## §12 구조 요약 (디자인 계약 대조)

| 계약 항목 | 구현 |
|---|---|
| 1. 위치·H2 | §11과 `## 인용 출처` 사이에 `## 12. LLM Adapter 및 Evaluation (Phase 5)`(:774) — H2 개수 12→13(`grep -c '^## '` = 13), H3 4→8(§11.1-11.4 + §12.1-12.4). 제목은 계약 원문(DEVELOPMENT_PLAN :129 Phase 5 헤더와 동일 어휘) — Worker 결정 2 |
| 2. 12.1 개요·파이프라인 (:792) | 한 줄 흐름(build_evaluation_context → build_evaluation_messages → OpenAIClient.chat_completion → EvaluationResult.model_validate_json → validate_evaluation_result → prompt_version 기록 → save_evaluation_result/reevaluate_repository) + 모듈 경로 표 11행(각 단계 파일:행번호) + 단계별 bold 단락 7종(Context Option A·caps / Prompt Version "eval-v1"·데이터 격리 / Adapter 요청·예외 매핑·retry 없음 / 스키마 score None=보류·confidence 3종 / 검증 3중·str↔UUID / 실행 래핑 3종·보류 헬퍼 / 영속화 호출당 1 커밋·재평가 append-only) |
| 3. 12.2 설정 (:895) | config.py LLM 키 5종 실측 표(키·타입·기본값·행번호 :35-39·.env 키 대조) + 로컬 엔드포인트 예시(Ollama 관례 — client.py:35-36 주석) + 안전 고지(AGENTS.md:105 영문 원문 인용 + ARCHITECTURE.md:288-289) + 로깅 규율(AGENTS.md:104 원문 + P5-1 보고서 — `self._api_key` private, snippet 200자 마스킹, 테스트명 2종 고정) |
| 4. 12.3 검증 명령 (:931) | §4 커맨드 계약 유지 확인(Phase 4 체크포인트 이후 frontend/pyproject/.github 변경 0 — git log 관측) + 이 태스크 백엔드 4건 exit 0 실측 + pytest 전체 593+4 직접 관측(증가 추이 489→509→531→559→574→593 보고서 인용) + Phase 5 신규 104건(7파일 일괄+파일별 collect 관측) + 마이그레이션 round trip(P5-5 보고서 Verification 표 인용, head 체인 직접 관측) + 모델 미연결 시 정적 분석 검증 경로(run_analysis LLM 비의존 — P3-4/P5-5 설계 근거 4 인용) + 완료 조건 매핑(:147-152) + 테스트 전략 요약(bold-lead) |
| 5. 12.4 한계·보류 (:987) | 제약 bullet 8건 — API 트리거 없음(Phase 7 이월) / llm_enabled 게이팅 호출자 정책 / 5-repo 조건 오너 대기 / 재평가 단위 테스트 중심(monkeypatch seam) / model_identifier 설정 모델명("" 경계 포함) / R1·R2 보류 / R3·R4 편차(PROJECT_CONTEXT 기록 대기) / FK PRAGMA 공백 계승 — 계약 열거 6건 전부 포함 + 보고서에서 선별한 R1-R4를 다루는 bullet 2건 추가 |
| 6. 인용 대조표 확장 | 26행 → 33행(+7): P5-1 `task_f1ee454f2f15`/`2f2b6c7`, P5-2 `task_f281c9fce879`/`b90f74e`, P5-3 `task_5625352afbe7`/`930b244`, P5-4 `task_b7580383b538`/`e875439`, P5-5 `task_ccaf31f7cf70`/`0f39285`(task ID + commit hash 내장 형식 — P3/P4 행 미러) + `backend/app/core/config.py` :34-39 + `docs/DEVELOPMENT_PLAN.md` Phase 5(:129-152). 기존 26행 무수정(삭제행 0으로 증명). Worker 결정 3(행 수·삽입 지점) |

분량: §12 본문 254행(+닫는 빈행 1 = 삽입 255행) vs §11 선례 223행 vs §10 선례 148행 —
계약 콘텐츠 목록(파이프라인 표·설정 실측 표·완료 조건 6건 매핑·제약 8건)가 Phase 4보다
표면적이 넓어 계약 완전성을 우선했다(Worker 결정 5).

## Verification (문서 전용 태스크 — 명령 계약 4건 + 추가 실측)

| Command/check (cwd 명시) | Result | Evidence |
|---|---|---|
| 명령 계약 #1: `.venv/Scripts/python.exe -m pip install -e ".[dev]"` (backend/) | PASS | exit 0 (의존성 변경 없음 — Phase 5 신규 의존성 0) |
| 명령 계약 #2: `.venv/Scripts/ruff.exe check .` (backend/) | PASS | exit 0, `All checks passed!` |
| 명령 계약 #3: `.venv/Scripts/ruff.exe format --check .` (backend/) | PASS | exit 0, `106 files already formatted` |
| 명령 계약 #4: `.venv/Scripts/python.exe -m pytest` (backend/) | PASS | exit 0, **`593 passed, 4 skipped, 1 warning in 21.19s`** — 기준선 593+4 유지 직접 관측(문서에 인용한 통과 수는 이 실행), 1 warning은 기존 Starlette/httpx2 deprecation |
| Phase 5 테스트 7파일 일괄 (backend/) | PASS | exit 0, `104 passed in 4.12s`; 파일별 `--collect-only` 개별 관측: test_llm_adapter 20 + test_context_builder 22 + test_output_schema 20 + test_evidence_validation 8 + test_evaluation_execution 15 + test_evaluation_persistence 10 + test_evaluation_orchestration 9 = 104(보고서 수치와 합산 일치) |
| 커밋 해시 실측: `git log --oneline` | PASS | P5-1 `2f2b6c7`, P5-2 `b90f74e`, P5-3 `930b244`, P5-4 `e875439`, P5-5 `0f39285` — 태스크 표 기재와 전부 일치; 인용 보강 해시 `72c9c07`(Phase 0-3), `f27c83e`(Phase 4 체크포인트), `c8aed06`(P4-5 선례)도 확인 |
| §4 계약 무변경 실측 | PASS | `git log f27c83e..HEAD -- frontend/ backend/pyproject.toml .github/` 출력 0건 — Phase 5 전 범위에서 커맨드 계약 관련 파일 무변경 |
| migration head 실측 | PASS | `alembic heads` (backend/) = `023842aaa24a (head)`; `alembic/versions/` 5파일 + `down_revision` 체인 대조: fdd62b51799c → 28f5a548b0c3 → 2fa00e246106 → ad7dcf45b38f → 023842aaa24a. round trip 명령 순서·관측값은 P5-5 보고서 Verification 표 인용(본 태스크 미재실행 — 임시 DB 관행) |
| 오염 scan (자기 추가분) | PASS | §12 블록(:774-1028) `grep -P '[\x{4e00}-\x{9fff}\x{3040}-\x{30ff}\x{0400}-\x{04ff}\x{200b}\x{0e00}-\x{0e7f}]'` (LC_ALL=C.UTF-8 강제 — Git Bash 로케일 회피, P4-5 비고 동일) **0건**(exit 1); 신규 대조표 7행 동일 스캔 0건; 전체 파일 `rg --pcre2` 동일 범위 **0건**(exit 1). 대조 검증: 오염 문자열(한자/가나/키릴/태국어 포함) 파이프 → exit 0 감지(양성), 한글 전문 → exit 1(음성 — 패턴이 한글을 오탐하지 않음) |
| pure insertion 증명 | PASS | `git diff --stat` = `262 insertions(+)`, 삭제 0; `git diff \| grep -c '^-[^-]'` = 0; hunk 2건만: `@@ -771,6 +771,261 @@`(§12 +255) + `@@ -798,6 +1053,13 @@`(대조표 +7) |
| 행 수 실측 | PASS | H2 `grep -c '^## '` = 13(12→13), H3 = 8(§11의 4 + §12의 4); 대조표 `awk '/^## 인용 출처/,0' \| grep -c '^| '` = 34(헤더 1 + **데이터 33행** = 기존 26 + 신규 7); 파일 1065행(wc -l 1064 — 트레일링 newline 없음 기존 상태 유지) |
| 행번호·상수 실측 대조 (HEAD `1efbfd6` 기준) | PASS | 전부 Read/grep으로 확인: config.py :35-39(키 5종·기본값), client.py :35-39/:66/:68/:77, exceptions.py :35, context.py :161/:399/:422-423, prompts.py :23/:26/:57, limits.py :21/:31, schemas.py :35/:83, validation.py :89, execution.py :65/:135/:145/:157, evaluation_persistence.py :41-46/:60/:117, evaluation_orchestration.py :30-34/:116, domain/evaluation/models.py :11-22/:68, analysis/models.py :126-129, analysis_orchestration.py :496, analysis_persistence.py :84, main.py :25/:44-50 |
| 문서 인용 행번호 실측 | PASS | DEVELOPMENT_PLAN.md :129-152(목표 :132, 작업 :134-144, 완료 조건 :147-152), ARCHITECTURE.md :88-95(§3 LLM)/:197-226(§6, 규칙 :218-223)/:227-239(§7)/:284-296(§10, :287-289), DATA_MODEL.md :87-102(Evaluation, :97 confidence, :102 score 주석), AGENTS.md :104-105(원문 2줄), .env.example :14-22(LLM 절) — 전부 Read/sed로 확인 |
| 테스트명 실측 | PASS | `test_api_key_never_appears_in_errors_or_logs`(test_llm_adapter.py:355), `test_parse_error_masks_echoed_api_key`(:287) 존재 확인 — §12.2 인용 |
| 라인엔딩·공백 | PASS | 삽입 행 xxd 스팟체크(:774/:1056) = LF(`0a`) — 기존 파일 관행 유지(HEAD blob CR 0건 확인); `git diff --check` exit 0; 추가분 트레일링 공백 0행 |
| §12 읽기검증(오탈자·한영 혼입·사실 대조) | PASS | 삽입분 전체 Read 재검토 — 1차 검독에서 결함 7건(지점 기준) 발견·수정: 한자 오염 1건(한자 문자열을 한국어 "외" 어휘로 교체), 한영 비문 4건("Treat되지"/"평가를produce"/"부터_existing"/"simply re-evaluate를" → 한국어), 띄어쓰기 2건("미지 정"→"미지정", 2개 지점). 이후 전체 재검독에서 1차 수정이 만든 중복 어미 1건("뿐이다/않는다")을 추가 수정하고, 커맨드 계약 표현 정밀화 1건("커맨드 계약 전부" → "커맨드 계약(백엔드 4건) 전부" — 실행 관측 범위와 일치, Worker 결정 6)을 보정했다. 수정 후 재검독·재스캔 클린 |
| 소유 범위 `git status --short` | PASS | 내 변경: `docs/DEVELOPMENT.md`(M) + 본 보고서. 무접촉 경로 변경 0건(`CURRENT_TASK.md`는 Orca 런타임 — 위 Files 참조) |

## Acceptance criteria

- [x] §12 추가 — 계약 권장 골격 그대로(H2 + overview + H3 4종 + 대조표 확장; 위치 §11-인용
  출처 사이)
- [x] 인용 대조표 갱신 — P5 보고서 5행(task ID + commit hash) + Newly cited 원천 2행
  (config.py :34-39, DEVELOPMENT_PLAN :129-152), 26→33행, 기존 행 무수정
- [x] pure insertion +262/-0, §1–11 삭제 0행, 무관 변경 0
- [x] 사실 기준 준수 — pytest 593+4 직접 실행 관측, config 기본값 직접 읽기, 행번호 실측,
  commit hash `git log` 확인, migration head 직접 관측
- [x] 오염 scan 0건(§12 블록 + 신규 행 + 전체 파일; 양성/음성 대조 포함)
- [x] 명령 계약 4건 전부 exit 0(문서 변경과 무관하게 기준선 유지 증빙)
- [x] owned path 외 무접촉(`backend/**`·`frontend/**`·타 문서·`.env*`·`.orca/**` — 보고서는
  Worker 결정 9)
- [x] 보고서 작성, commit/push 없음, `worker_done` 정확히 1회(본 보고서 제출과 함께 전송)

## Risks and limitations

- **행번호 드리프트 가능**: 인용한 코드 행번호는 현재 커밋(`1efbfd6`, §12 삽입 전) 기준
  실측이다 — 이후 코드 편집 시 드리프트한다(§10/§11의 동일 한계). 상수명·함수명이 행번호와
  함께 인용돼 있어 grep 복원이 가능하다.
- **분량 편차**: §12 본문 254행 vs §11 선례 223행 vs §10 선례 148행 — 계약 콘텐츠 목록상
  불가피(Worker 결정 5). Coordinator가 엄격 미러를 요구하면 모듈 경로 표·제약 bullet부터
  축약 가능.
- **migration round trip 미재실행**: round trip 명령 순서·관측값(`023842aaa24a` ↔
  `ad7dcf45b38f`, check 문구)은 P5-5 보고서 Verification 표 인용이다 — 본 태스크는 head
  체인(`alembic heads` + down_revision 대조)만 직접 관측했다. 임시 sqlite DB 재생성은
  Settlement/QA 관행이다.
- **R1-R4 인용 방식**: PROJECT_CONTEXT §7.6은 아직 존재하지 않아(체크포인트 이월 — STATE.md)
  §12.4의 R1-R4 사실은 P5-3/P5-4/P5-5 보고서에서 인용한다. 체크포인트에서 §7.6이 기록되면
  §12.4 인용원 보강(또는 STATE 비의존 표현 유지)을 Coordinator가 판단해야 한다.
- **:147/:151 완료 조건은 문서 내 검증 불가**: "로컬 LLM 엔드포인트 연결"·"최소 5개 서로
  다른 성격의 레포 평가"는 엔드포인트 환경이 필요한 acceptance 활동이다 — §12.3/§12.4에
  오너 대기 상태로 기록했고, 문서가 이를 충족했다고 주장하지 않았다.
- **STATE.md 비인용**: 오너 대기·model_identifier "" 경계 ruling의 1차 기록지인 STATE.md는
  §12 본문에서 인용하지 않았다(Worker 결정 8) — 동일 사실은 P5-5 보고서 Risks 원문으로
  인용한다.

## Remaining work

- Coordinator: Worker 결정 1-9 수락/조정(특히 결정 3 대조표 행 구성, 결정 5 분량, 결정 6
  표현 정밀화), Settlement 시 오염 재스캔(관행), §12 읽기 전용 검증.
- QA 게이트(P4-6/P3-6 패턴): §12 사실 스팟체크(상수 행번호·commit hash·테스트 수치·
  대조표 행 수) + 완료 조건 :147-152 검증 경로 재확인.
- 체크포인트 이월(본 태스크 범위 밖): PROJECT_CONTEXT §7.6 기록(R1-R4 + 워커 ruling 일괄)
  — 기록 시 §12.4 인용원 검토.
- 본 태스크의 잔여 작업 없음 — 문서화·검증·보고 전부 완료(커밋은 금지 사항이라 미실행).

## Worker 결정 기록 (스펙 미기재/모호 항목 — smallest reasonable choice, 이의 시 Coordinator 조정)

1. **H3 하위 구조 = 계약 권장 골격 원문**: 계약은 "H3 하위 구조는 워커 판단"이라 했으나
   권장 골격에 명시적인 4종(12.1 개요·파이프라인 / 12.2 설정 / 12.3 검증 명령 /
   12.4 한계·보류)을 제시했다 — P4-5 결정 1 선례(계약 명시 헤더 목록 우선)대로 H3 4종을
   사용한다. §10/§11의 "제약 및 이월" bold-lead 내용은 계약 골격상 12.4 H3 내부에
   통합했다(별도 bold 블록 미창설). "테스트 전략 요약"은 12.3 말단에 bold-lead 블록으로
   배치했다(검증 주제 인접 — §10은 최후단, §11은 11.4 뒤 배치로 선례 간 위치가 달라
   임의 선택지 중 하나). 이의 시 헤더 4줄을 bold-lead로 변환하거나 블록 위치 이동 수준이다.
2. **§12 제목 = 계약 원문**: `## 12. LLM Adapter 및 Evaluation (Phase 5)` — STATE.md의
   축약 표기("Evaluation (Phase 5)")가 아니라 태스크 디자인 계약의 명시 헤더를 사용하고,
   DEVELOPMENT_PLAN :129 Phase 5 헤더("LLM Adapter 및 Evaluation")와 동일 어휘로 맞췄다.
3. **대조표 신규 행 구성(+7)과 삽입 지점**: 계약은 "P5-1~P5-5 보고서 5행 + §12에서 새로
   인용하는 원천(config.py line, DEVELOPMENT_PLAN :129-152 등)"이라 했다 — 명시 원천 2종
   (config.py :34-39, DEVELOPMENT_PLAN Phase 5(:129-152))을 행으로 추가하고 "등"의 나머지
  는 §10/§11 선례를 따랐다: ARCHITECTURE.md/DATA_MODEL.md는 본문 인용만 하고 행을 만들지
   않는다(선례에서 이 두 문서는 §10/§11에서 행 없음 — Phase 5만 행을 만들면 phase 간
   비대칭이 생긴다). 삽입 지점은 P4-4 행 뒤·ci.yml 행 앞(P3-5/P4-5 선례 — phase 보고서
   행 그룹, 인프라 행은 말단). 확장 후 데이터 33행(헤더 포함 `^| ` 34).
4. **완료 조건 매핑 위치**: 계약 골격에 완료 조건 전용 하위 섹션이 없다(§11.4와 대조적) —
   §10의 "완료 조건 매핑" bold-lead 선례를 따라 12.3 내부 블록으로 배치했다(:148/:149/
   :150/:152 검증 경로 + :147/:151 오너 대기).
5. **분량(본문 254행 vs 선례 223/148행)**: 계약 콘텐츠 목록(모듈 경로 표 11행, 설정
   실측 표, 완료 조건 6건, 제약 8건, 단계별 계약 요약)을 선례 분량에 맞추면 계약 항목
   삭제가 필요하다 — 계약 완전성을 우선하고 편차를 보고했다.
6. **표현 정밀화("커맨드 계약(백엔드 4건)")**: 테스트 전략 요약의 "커맨드 계약 전부
   exit 0이다"는 §4 계약 전체(명령 8건)를 암시할 수 있다 — 이 태스크에서 실제로 실행해
   exit 0을 관측한 백엔드 4건으로 범위를 한정해 "커맨드 계약(백엔드 4건) 전부 exit 0이다"로
   수정했다(관측 사실과 주장의 범위 일치). 이의 시 원문 표현 복원 수준이다.
7. **행번호 인용에 HEAD 해시 미부기**: §10/§11 본문 선례가 path:line 단독 인용(HEAD 해시는
   보고서에만 기록)인 것을 미러했다 — 행번호는 HEAD `1efbfd6`(삽입 전) 기준 실측이며
   드리프트 한계는 본 보고서 Risks에 기록한다(P3-5 settlement "행 번호 인용 관행 수락"
   선례).
8. **STATE.md 비인용**: 문서 대조표 선례가 인용하는 원천은 보고서·설계 문서·소스·환경
   파일이다 — STATE.md는 정산마다 갱신되는 living 상태 파일이라 행번호·문구가 흔들린다.
   오너 대기(:151)와 model_identifier "" 경계는 P5-5 보고서 Risks 원문 + 태스크 계약
   지시("오너 대기" 기록)로 충족하고 STATE.md를 인용원 테이블에 넣지 않았다.
9. **보고서 경로와 `.orca/**` 무접촉 목록의 관계**: 태스크 Report 절이
   `.orca/state/reports/<task-id>-implementer.md` 저지를 명시적으로 지시했다 — 무접촉
   목록은 오케스트레이션 상태·코드 변경 금지로 읽고, P0-3~P4-5 전 워커가 동일 경로에
   보고서를 작성한 관행대로 산출물을 작성했다(`CURRENT_TASK.md` 무접촉 유지).