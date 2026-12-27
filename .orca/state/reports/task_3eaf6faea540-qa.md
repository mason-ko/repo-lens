# Phase 9-4 QA 게이트 — QA 보고서

- Task ID: task_3eaf6faea540
- Dispatch ID: ctx_818a5902107c
- Report outcome: SUCCEEDED
- Date: 2026-12-28
- Worker session: orca_session_id:122a7575-6027-492a-8b3e-a770a2379335
- 감사 pin: `23c41d1` (디스패치 pin, 6커밋 범위) — 관측 시점 HEAD `fb3ec6d` (감사 중 live settlement drift, §9.4 투명 기록)
- Owned path: 본 보고서 외 0 — 코드/문서 편집 0, commit/push 0, findings → NC 라우팅만 (R-94.1, P8-8 선례)
- 감사 산출물: chat-scratch(저장소 밖) `qa_p94/audit_p94.py` + `audit_results.txt` — 미커밋(owned-path 규율), 재현 = 스크립트 재실행

## 1. Verdict

**APPROVED — blocking 0** (Phase 9 wave 4/4 QA 게이트, 신규 결함 0).

- 커맨드 계약 8종 + alembic 단선 + openapi 19·20 — 독립 재실행 exact pin 전량 일치 (§2)
- 안전 감사 9항 위반 0 (§3) — 시크릿 0, 템플릿 산출물 무변화 proof, 코드 무접촉 proof
- 규율 감사 6항 위반 0 (§4) — 단일 출처·한정어·정직 프레이밍·wc 관행 전부 정합
- 완료 조건 5건 판정: 충족 3 (:238/:240/:241) + 오너 대기 정직 1 (:239) + 분할 정직 1 (:242 준비 충족 + 오너 액션 대기) (§5)
- 인용 감사 378 checks: PASS 371 / FAIL 5 / OBS 2 — FAIL 5건 triage 완료: 실 findings 1 (P94-NC-2 라우팅) + check-side 아티팩트 4 (투명 기록, W-Q9 선례 계승) (§7/§13)
- 신규 NC 후보 2건 (P94-NC-1 / P94-NC-2 — 비결함, 문서-pass 라우팅) + 관측 2건 (OBS-1 / OBS-2 — 비결함)
- §4.3 adjudication: 옵션 2 보충 수준 허용 권고 (§8)
- 오염 스캔: 감사 8파일 0 hit + 양성 대조 6/6 + 픽스처 삭제 + 보고서 초안 자기 적발 규율 (§12)

## 2. 커맨드 계약 재실행 (R-94.2)

| 커맨드 | exact pin | 재실행 관측 (본 세션) | 판정 |
|---|---|---|---|
| backend pytest (-rs) | 897 passed + 4 skipped | "897 passed, 4 skipped, 1 warning in 41.64s" — exit 0. skip 4건 전부 "OS refuses symlink creation (Windows without developer mode)" = test_file_scanner.py :179/:199/:216 + test_workspace_paths.py :135 — P8-8 동일 | 일치 |
| ruff check | All checks passed | "All checks passed!" — exit 0 | 일치 |
| ruff format --check | 158 files | "158 files already formatted" — exit 0 | 일치 |
| pip install -e (skip) | pyproject 무접촉 proof | pyproject.toml 최종 커밋 f8f6527 + 4a496ec..HEAD diff 0 — skip 선례 유지 proof | 일치 |
| npm ci | vulnerabilities 0 | "found 0 vulnerabilities" | 일치 |
| npm run lint | exit 0 | exit 0 (무출력) | 일치 |
| frontend test | 314 passed · 36 files | "Tests 314 passed (314)" + "Test Files 36 passed (36)" — exit 0 | 일치 |
| frontend build | 182 modules · 359.93 kB | "182 modules transformed" · "built in 172ms" · index js 359.93 kB (gzip 106.30) — exit 0 | 일치 |
| alembic heads | 단선 head 4cb172bedbba | 단선 head 4cb172bedbba (7파일 체인) | 일치 |
| openapi 표면 | 19 paths · 20 operations | 19 paths / 20 operations (GET 13 + POST 7) | 일치 |

- venv 경로 관행: `backend/.venv/Scripts/pytest.exe|ruff.exe|python.exe|alembic.exe` 명시 호출 — bare PATH 함정 실증 (본 세션: 시스템 Python 3.11 bare 호출 ModuleNotFoundError + 파이프 exit-code 마스킹 관측 → `echo EXIT=$?` 명시 캡처로 전환). P8-8 §2 선례 + §11 항목 10
- 베이스라인 추이: 897+4 / 314·36 / 158 / 182·359.93 kB — 4-wave 무drift (P9-1 32.60s / P9-2 29.82s / P9-3 32.84s / P9-4 41.64s — 소요 시간 편차 = 머신 상태, 카운트 exact 일치)

## 3. 안전 감사 (R-94.3)

| 항목 | 결과 | 근거 |
|---|---|---|
| 시크릿/머신-로컬 상태 0 | PASS | 시크릿 패턴 11종 × 감사 8파일 = 88 checks — 87 PASS + 1 placeholder 오탐 (ONBOARDING :105 각괄호 형태 토큰 placeholder — 설정 지시문, SYNTHETIC-OK 분류, P8-8 :96 선례). orca session/dispatch id + local-state path 패턴 0 hit |
| .env 내용 미읽기 관행 | PASS | .env (453 B) + frontend/.env (223 B) — ls + git check-ignore만 (.gitignore:6 ".env" 패턴이 두 경로 모두 커버 확인), 내용 읽기 0 |
| 이슈 템플릿 시크릿 주의 내장 | PASS | bug_report :6-7 + feature_request 시크릿 주의 절 내장 — DATA_PRIVACY §4 + AGENTS 안전 규칙 링크 참조 |
| AGENTS 안전 규칙 verbatim | PASS | :100-107 8규칙 영문 원문 — 인용 지점 (ONBOARDING §3, DATA_PRIVACY :214-215) byte-match (인용 감사 PASS 포함) |
| 저장소 스크립트 실행 0 | PASS | 감사 = 정적 읽기 (grep/diff/ls/sed read) — 테스트 실행 = §2 커맨드 계약 범위 (게이트 스펙 예외 조항) |
| GitHub 쓰기 0 / push 0 / 파괴 0 | PASS | 감사 중 원격 조작 0 — 오염 픽스처 = chat-scratch (저장소 밖) 스캔 후 삭제 — 쓰기 = 본 보고서 1파일 |
| 템플릿 산출물 무변화 | PASS | git diff 4a496ec..HEAD — AGENTS.md / .orca/prompts / .orca/scripts / COORDINATOR / ORCHESTRATION / START_HERE / protocols / workers / .github/workflows / PROJECT_CONTEXT = diff 0 (empty) |
| README Orca 절 무접촉 | PASS | 누적 4 hunks 전부 제품 영역 (:31/:58/:82/:102 — old측 :31/:57/:75/:102) — Orca 템플릿 절 (:107 "---" 구분선 / :109 H2 → :318 EOF) 경계 밖 0 |
| inventory 12행 클레임 | PASS | P9-3 보고서 :112-125 inventory 표 = 12행 재확인 (전 행 "오너 큐" 등급) — "수정·삭제 0" 클레임이 무변화 diff empty와 정합 |
| 코드 무접촉 | PASS | backend/ frontend/ 누적 diff 0 — name-only 14파일 = 제품 문서 8 + state 2 + 보고서 4만 (§9.1) |

## 4. 규율 감사 (R-94.4)

| 항목 | 결과 | 근거 |
|---|---|---|
| 단일 출처 인용 관행 | PASS | CONTRIBUTING 커맨드 재게재 0 (pytest/npm/ruff/vitest/897/314 grep 0 hit — 링크만) — RELEASE_CHECKLIST :50 단일 출처 pointer (DEVELOPMENT.md) + §1 관측값 한정어 |
| 문서 내 코드 행번호 인용 0 | PASS | P9-2 결정 9 — 감사 8파일 lineno 스캔 0 hit (문서 측 코드 행번호 앵커 패턴 부재) |
| point-in-time 한정어 | PASS | 16 checks PASS — ONBOARDING §5 (897+4·314·36 한정어) / RELEASE §1 ("추가되면 수치 베이스라인은 갱신된다" 조건절) / §4 (관측된 버전만 — Git CLI 등 미관측 미기재) |
| 정직 프레이밍 | PASS | "관측 아님 / 미관측 / 관측 표면 밖" — CONTRIBUTING :49/:51/:54 (기여 흐름 = GitHub 플랫폼 표준 도출, "관측 관행 아님" P9-1 선례 명시) + ONBOARDING 크로스 플랫폼 "관측하지 않았다" |
| wc 관행 | PASS | 신규 7문서 wc exact (253/261/20/75/33/27/57) + CR 0 ×7 + 미종료행 관행 (content = wc+1: 254/262/21/76/34/28/58) — 신규 파일 stat +1 정합 (21/76/34/28/58 + 262) |
| README EOL 이분 표면 | PASS (기록) | blob LF (checkpoint 4a496ec cr=0 / HEAD cr=0, nl=318) + worktree CRLF (cr=318 = wc 318, hunks 수준 혼합 0) — core.autocrlf=true, .gitattributes 부재 — P9-2 settlement 클레임 "README CRLF 318 = 기존 i/lf w/crlf" exact 재현. hunk numstat (+14/-1 · +2/-0) = EOL 반전 0의 증거 |
| U+ 코드포인트 표기 | PASS | 오염 기술 전량 U+00A7 형식 — settlement/보고서 리터럴 글리프 혼입 0 (비한자 덤프 재확인 — §12) |

## 5. 완료 조건 5건 판정 (R-94.5 — DP :238-242 원문, 독립 표면 검증, 판정 전사 0)

| 조건 (DP 원문) | 판정 | 독립 검증 근거 |
|---|---|---|
| :238 "새 사용자가 문서에 따라 실행 가능" | 충족 | ONBOARDING §2 8단계 (per-step cwd + 기대결과) = 커맨드 계약 미러 — 본 세션 8/8 독립 재실행 exact (§2). 선행 조건 표 (Python 3.13.x / Node 26 LTS / Git CLI) = DEVELOPMENT :19-21 관측값 일치 |
| :239 "로컬 LLM 설정으로 분석 가능" | 오너 대기 정직 | 실엔드포인트 (로컬 LLM 서버) 미수행 — :198 (P7-10) / :147 / :151 동일 등급 선례. 문서 표면 = ONBOARDING §4 (5필드 표 + 활성화 절차 + 409 verbatim 3메시지 + 트리거 게이팅 정직 정확화). 코드 표면 = evaluation_orchestration.py :30-34 게이팅 정책 + routes/reevaluation.py:27-28 docstring (LLM 독립 불변식) 재확인 |
| :240 "토큰과 비공개 코드 보호 원칙 문서화" | 충족 | DATA_PRIVACY §4 (4.1 토큰 / 4.2 전송 경계 / 4.3 비신뢰 입력 / 4.4 쓰기 금지 / 4.5 개인정보 요약) + AGENTS :100-107 verbatim + 이슈 템플릿 시크릿 주의 내장 |
| :241 "핵심 기능 테스트 통과" | 충족 | 897+4 / 314·36 본 세션 독립 재실행 관측 (skip 4 = Windows symlink 정직 분리 — §2) |
| :242 "공개 가능한 README 및 라이선스 준비" | 준비 충족 + 오너 액션 대기 분할 정직 | README 제품 영역 완결 (303→318, 4 hunks 전부 제품 영역) + LICENSE MIT 제안 + "[Owner name]" placeholder + RELEASE §5 등재. 실명 채움 / 최종 선택 = 오너 큐 (items 3/6) — 파일 표면 준비는 충족, 공개 실행 액션은 오너 영역 |

## 6. 작업 10건 매핑 (DP :226-235 → wave 산출물)

| 작업 (DP 원문) | wave 산출물 | 판정 |
|---|---|---|
| :226 "설치 및 실행 문서" | P9-1 ONBOARDING §1-§2 (도구 정체성 + MVP 제외 mirror + 선행 조건 + 8단계 + 데이터 위치 + 크로스 플랫폼) | 충족 |
| :227 "GitHub 연결 문서" | ONBOARDING §3 (토큰 설정 + 읽기 전용 scope 예시 수준 + 사용 경로 + 보안 요약 verbatim + P9-2 예고) | 충족 |
| :228 "로컬 LLM 설정 문서" | ONBOARDING §4 (5필드 표 + 활성화 절차 + 409 verbatim + 트리거 게이팅 + 외부 엔드포인트 경계) | 충족 (실엔드포인트 검증 = 오너 대기, §5 :239 동일 등급) |
| :229 "데이터 보관·삭제 및 개인정보 문서" | P9-2 DATA_PRIVACY §2 보관 / §3 삭제 / §4 원칙 | 충족 |
| :230 "테스트 및 샘플 Fixture" | ONBOARDING §5 (베이스라인 수치 + skip 4 정직 + Fixture 2 표면 + CI) | 문서 표면 충족 — samples/ 전용 자산 = 오너 큐 (P9-1 기록 계승, §14 item 5) |
| :231 "Docker 실행은 필요성이 확인된 경우 추가" | P9-3 Docker 부재 관측 (Dockerfile/compose 0 — ls) + 평가 재료 4건 + 필요성 미확인 결론 초안 | 조건절 정직 처리 — 조건 ("필요성이 확인된 경우") 미충족 상태에서 미작성 = 규율 정합, 평가 재료는 P9-3 보고서에 기록 |
| :232 "라이선스 선택" | P9-3 LICENSE (MIT 제안 + placeholder + pure ASCII + 원문 verbatim + 최종 byte 0x2e) | 제안 충족 — 최종 선택 / 실명 = 오너 큐 (§14 items 3/6) |
| :233 "CONTRIBUTING" | P9-3 CONTRIBUTING.md (75 wc — 기여 흐름 도출 + AGENTS Git 규칙 미러 "Keep changes small and reviewable") | 충족 (단, :51-52 bracket 관찰 = P94-NC-1 — §7) |
| :234 "이슈 템플릿" | P9-3 bug_report (33 wc) + feature_request (27 wc) — frontmatter name/about만 + 시크릿 주의 + MVP 제외 mirror 6종 | 충족 — 형식 확정 (GitHub UI 관측 후) = 오너 큐 (§14 item 7) |
| :235 "릴리스 체크리스트" | P9-3 RELEASE_CHECKLIST (57 wc — §1 검증 명령 계약 / §2 인용 drift / §3 체크포인트 관행 / §4 버전 호환 / §5 공개 표면) | 충족 |

## 7. 인용 감사 전수 (R-94.6 — 3-wave 인용 표면)

방법: flex byte-literal 매칭 (행 래핑 허용 — 인용 내 공백을 \s+ 정규화) + 절명 실재 검증 + 코드 앵커 HEAD 실측. 총계: **quote 87 PASS / anchor 76 PASS / §4.3 증거 15+5 PASS / NC-1 지속 3 PASS / MVP mirror 8 PASS / DP :226-242 verbatim PASS — DRIFT 0 / 오류 0**. 예외 4행 전수 표:

| 인용 | 출처 | 판정 |
|---|---|---|
| "…Fixture 저장소로 수집·분석 흐름을 검증한다" (권장 시작 순서 #4 인용) | README :56 원문 "…검증합니다." | **P94-NC-2** — 인용 내 종결 어미 정규화 (한다 vs 합니다 — 평서형 인용 프레임 "…는 것은:" 문법 동기). 내용 일치 · 출처 정확 · 앞부분 byte-match — 비결함 → 문서-pass 라우팅 (W-Q2) |
| "정적 분석은 LLM 없이 동작" (완료 조건 귀속) | routes/reevaluation.py:27-28 docstring | **OBS-1** — docstring 일치 (행 래핑 span — flex 검증)하며 docstring 자체가 완료 조건으로 라벨. 단 DP :152 원문은 상이 ("모델 미연결 시 정적 분석 기능은 정상 동작") — semantic match. ONBOARDING이 DP verbatim을 클레임하지 않음 → 비결함 (W-Q4) |
| "downgrade base는 DB 파일을 삭제하지 않는다…" 인용 | DEVELOPMENT.md :118 | **OBS-2** — 인용 내 backtick 정규화 (원문에 "downgrade base" backtick 존재, 인용은 제거) — 내용 byte-identical (backtick 제거 modulo 일치) → 포매팅 정규화 등급 (W-Q5) |
| "(.github/는 workflows/만)" bracket 보충 | CONTRIBUTING.md :51-52 | **P94-NC-1** — HEAD에서 stale: ISSUE_TEMPLATE/ 존재 (같은 wave 23c41d1에서 생성) + :56 (".github/ISSUE_TEMPLATE/(버그·기능 제안 템플릿)") 내부 긴장. 부재 클레임 본문 (PR 템플릿 / CODE_OF_CONDUCT)은 유효. point-in-time 한정어 결여 (R-94.4 규율) → 문서-pass 라우팅 (W-Q1) |

대표 PASS 행 (전량은 감사 스크립트 결과 파일):
- AGENTS.md :20/:68/:76/:100-107/:125 — verbatim byte-match (영문 원문)
- ARCHITECTURE.md §10 :286-295 — 한국어 인용 8건 + :294 "Git 명령은 shell=True를 사용하지 않습니다."
- DATA_MODEL.md :9/:137/:183-184 인용 + §2 엔티티 9개 — 절 귀속 정확
- 409 고정 메시지 3종 — routes/reevaluation.py:134-135 + routes/comparison.py:189-190 byte-match
- 코드 앵커: config.py :12-13/:20/:35-39 (LLM 5필드 defaults exact) / paths.py :97 build_clone_url / ci.yml :1 헤더 "Phase 0-7: basic CI" / detailHelpers.ts:113-119 (409 passthrough) / runner.py :15/:77 scrub / security.py :14 mask_secret / session.py :30 resolve_database_url / alembic.ini :147-148 StreamHandler / main.py :46 basicConfig / http.ts :96 fetch / analysis_fixtures.py:1-8 docstring (tmp_path + real local git + no network + gpgsign — :3-4 행 span, check-side off-by-one으로 triage된 앵커)
- README MVP 제외 6 bullets ↔ ONBOARDING §1 mirror byte-identical (README :44-49)
- DP :226-235 작업 10건 + :238-242 조건 5건 원문 verbatim

wave 보고서 클레임 스팟체크:
- 행수: 252 (ONBOARDING 작성 시점 wc — af5e839 stat +253 = content 253, P9-2 +5/-4 → 현재 wc 253 = P9-2 settlement "252→253" 클레임 정합) / 261 / 20 / 75 / 33 / 27 / 57 — 전부 exact
- hunk 수: README P9-1 3 hunks (헤더 산술: @@ -31,6 +31,7 = +1/-0 · @@ -57,7 +58,13 = +7/-1 · @@ -75,6 +82,12 = +6/-0 — 합 +14/-1 numstat 일치) + P9-2 1 hunk (@@ -102,6 +102,8 = +2/-0) = 누적 4 — 전부 제품 영역
- 덤프 개수: DATA_PRIVACY §×71/·×78/—×87/→×6 · CONTRIBUTING §×11/·×32/—×18 · bug §×2/·×6/—×3 · feature §×1/·×7/—×3 · RELEASE §×11/·×13/—×15 — settlement 클레임 exact (dump-count 16 checks)
- P9-1 hunk-b "+6/-1" vs 실측 "+7/-1" — 헤더 산술로 실측 (+7/-1) 재도출 확인 — settled 관측 (STATE :38) 재확인, 신규 액션 0

## 8. §4.3 adjudication (P9-2 settlement 관측 — 3선택지)

증거 체인 (DATA_PRIVACY :216-218 bracket 보충 "(README 기술 스택 초안 — shell=True 금지)"):
1. README :96 실질 — "Git CLI를 안전한 인자 배열 방식으로 호출" verbatim 확인 (인용 일치)
2. "shell=True" 문자 — README 내 부재 (0 hit 확인)
3. ARCHITECTURE.md :294 — "Git 명령은 shell=True를 사용하지 않습니다." 독립 강화
4. AGENTS.md :101 — "Never use shell=True for Git commands." — 같은 절에서 3행 위 (DATA_PRIVACY :214-215)에 verbatim 인용됨

**판정 권고: 옵션 2 — 보충 수준 허용** (→ W-Q3 확인). 근거: (a) 비-verbatim 형태 — bracket 보충에 인용 부호가 없음, (b) 실질 일치 — README 귀속 대상 ("안전한 인자 배열 방식으로 호출")이 verbatim, (c) 규칙 원문이 절 내 존재 — AGENTS :101 verbatim + ARCHITECTURE :294 강화, (d) 사실 오류 0 — "shell=True 금지"는 참인 프로젝트 규칙. 옵션 1 (수정 라우팅) 불요 — 사실 오류 없음. 옵션 3 (종결)도 가능하나 §11 항목 4 (인용 충실도 등급) 기록으로 선례 제도화 권고. 부가: dash 구조가 README 귀속으로 읽힐 여지(모호성)는 관트로 기록 — 수정 의무 아님.

## 9. 크로스-wave 정합 (R-94.7)

### 9.1 누적 diff 분해 (4a496ec → HEAD)

per-commit numstat (7커밋): 5630181 219/10 (3파일) · af5e839 267/1 (2) · 28fa085 291/14 (3) · 51cf14b 269/4 (3) · 1713933 316/12 (3) · 23c41d1 217/0 (5) · fb3ec6d 326/12 (3) — 합 +1905/-53.

- 디스패치 pin 범위 (4a496ec..23c41d1, 6커밋): net 13파일 +1553/-15 — delta +26/-26 = CURRENT_TASK 재편집 16/16 + STATE 재편집 6/6 + ONBOARDING 범위 내 재편집 4/4 (af5e839 +253 → 51cf14b +5/-4)
- 관측 시점 (..fb3ec6d, 7커밋): net 14파일 +1867/-15 — delta +38/-38 = CURRENT_TASK 24/24 + STATE 10/10 + ONBOARDING 4/4 (fb3ec6d STATE 6/4 중 삭제 4행 = 범위 내 삽입행의 상쇄 — net deletions 불변 15)
- per-file net (7커밋): 제품 문서 8 (ONBOARDING 254/0 · DATA_PRIVACY 262/0 · LICENSE 21/0 · CONTRIBUTING 76/0 · bug 34/0 · feature 28/0 · RELEASE 58/0 · README 16/1) + state 2 (CURRENT_TASK 8/8 · STATE 14/6) + 보고서 4 (P8-8 QA 207/0 · P9-1 275/0 · P9-2 302/0 · P9-3 312/0)

### 9.2 베이스라인 추이

897+4 — 4-wave 무drift (P9-1 32.60s / P9-2 29.82s / P9-3 32.84s / P9-4 41.64s). frontend 314·36 / build 182·359.93 kB / ruff 158 — 전 wave exact. skip 4 사유 (Windows symlink) 4-wave 동일.

### 9.3 frontend/코드 무접촉 proof

backend/ frontend/ 누적 diff 0 — name-only 14파일 = 문서/state/보고서만. 3-wave "코드 무접촉" settlement 클레임 재확인.

### 9.4 Live settlement drift 기록 (투명)

`fb3ec6d` (P9-3 settlement + 보고서 커밋, 02:38:12 +0900)가 감사 중에 발생 — state-only (CURRENT_TASK 8/8 + STATE 6/4 + P9-3 보고서 312/0). 인용 표면 (제품 문서 8파일) 무영향 — 감사 pin 23c41d1 트리 검증은 유효. P9-1 worker decision (d) "날짜 기반 사실 근거" 선례 (moving-hash drift 방지) 계승 — 본 보고서는 hash pin + 콘텐츠 검증 인용 사용.

### 9.5 settlement drift 클레임 재확인

- P9-3 HEAD drift 클레임 (51cf14b..1713933 = state 3파일 +316/-12) — 1713933 numstat 316/12 exact 일치
- P9-2 README 클레임 (316→318 +2/-0 hunk 1) — 51cf14b README numstat +2/-0 · 헤더 @@ -102,6 +102,8 @@ 일치
- P9-1 README 클레임 (303→316 +14/-1 3 hunks) — af5e839 numstat +14/-1 · 헤더 3건 일치
- spec 자기 오염 클레임 (STATE :41): U+00A7 ×38 / U+00B7 ×46 / U+2014 ×58 / U+2192 ×12 — spec 파일 (.orca/tmp/ — gitignore :4 커버) 실측 dump exact 일치 + rescan 6-range 0 hit 재현 (wc 133)

### 9.6 README 진화

303 →(P9-1 +14/-1, 3 hunks)→ 316 →(P9-2 +2/-0, 1 hunk)→ 318 →(P9-3 무접촉)→ 318. Orca 템플릿 절 (:107-318) 전 wave 무접촉. quickstart 8단계 = context line 무변화.

## 10. NC 큐 adjudication (R-94.8)

| 항목 | 상태 재확인 | P9-4 처분 |
|---|---|---|
| NC-B (schemas/evaluation.py :141-142) | 지속 확인 (앵커 재실측) | 유지 — 코드 접촉 wave 라우팅 |
| NC-C (evidence.ts 내부 인용 ":9-50" — 실측 docstring :1-66, wc 149) | 지속 확인 | 유지 — 코드 접촉 wave 라우팅 |
| NC-1 (DEVELOPMENT :839/:841 — prompts.py :26/:57 stale — 실측 :35 "eval-v2" / :38 / :70, wc 99) | 지속 확인 (3 checks) | 유지 — 코드 접촉 wave 라우팅 |
| drift 7좌표 (:1386-1387/:1412-1414/:1467-1470/:1532-1539/:1673/:1697/:1698) | stale 내용 verbatim 유지 확인 | 유지 — 기록만, 무수정 |
| §4.3 후보 (P9-2 관측) | 증거 4건 (§8) | 보충 수준 허용 권고 → W-Q3 |
| P94-NC-1 (신규) | CONTRIBUTING :51-52 bracket 보충 stale | 문서-pass 라우팅 → W-Q1 |
| P94-NC-2 (신규) | ONBOARDING :222-223 인용 종결 어미 정규화 | 문서-pass 라우팅 → W-Q2 |
| OBS-1 / OBS-2 (신규) | 인용 귀속 / backtick 정규화 | 비결함 — W-Q4 / W-Q5 |

신규 findings 직접 수정 0 (R-94.1 — 라우팅만). 기존 4건 (NC-B/NC-C/NC-1/drift 7) — P9 wave가 코드 무접촉이므로 상태 quo 유지가 정확 (코드 접촉 wave 수렴 대상).

## 11. §7.10 초안 (Phase 9 통합 결정 — R-94.9: 보고서 섹션만 — QA 직접 편집 금지, Coordinator가 체크포인트에서 PROJECT_CONTEXT로 재구성 — §7.9 granularity 선례)

1. **Phase 9 wave 구조**: 문서-only 4-wave (implementer 3 + QA 게이트 1) — 코드 접촉 전 구간 0 (누적 diff proof), settlement APPROVED ×4를 QA 게이트가 재확인
2. **wc 관행 계승**: 신규 문서 미종료행 (content = wc+1 = stat 삽입행) + CR 0 — wave 7파일 재확인. 보고서 파일도 동일 관행 (P8-8 선례 — 본 보고서)
3. **README EOL 이분 표면 기록**: blob LF (core.autocrlf=true — checkout smudge → worktree CRLF 318) — EOL 감사는 blob/worktree 표면을 분리 기록해야 오탐 없음 (P9-2 클레임 "기존 i/lf w/crlf" exact 재현 — 본 세션 스크립트 FAIL#4 인스턴스)
4. **인용 충실도 등급**: byte-match 원칙 + 정규화 허용 등급 (backtick / 종결 어미 예의) — 허용 등급 = 비결함 관측 + 기록 의무, 구조 변경 = NC 라우팅. P94-NC-2 / OBS-2 / §4.3 선례
5. **단일 출처 인용 관행**: CONTRIBUTING 링크-only 선례 (커맨드 표 재게재 0) — RELEASE_CHECKLIST 단일 출처 pointer + point-in-time 한정어 구성
6. **point-in-time 한정어 규율**: 베이스라인 수치/버전 수치는 "작성 시점 관측값" + "추가되면 갱신된다" 조건절 동반 — RELEASE §1/§4 선례 (897+4 등 — 4-wave drift 0 유지)
7. **정직 프레이밍 3등급**: 관측됨 / 관측되지 않음 / 관측 표면 밖 — CONTRIBUTING 기여 흐름 도출 선례 (P9-1 "관측하지 않았다" 계승)
8. **생성 손상 다층 검증**: 자기 검토 6 + read-back 4 (P9-2 보고서 :121-132) / read-back 자기 교정 (P9-3 Source of Truth 귀속) / spec 18 hit 8행 (P9-4 — STATE :41, 10 Edits 한국어 순어 교체) → 최종 스캐너 0 + 시각 read-back 규율 (비라틴 blind-spot — P8-7 계승)
9. **오염 스캔 운용**: 6-range + invisible 확장 + chr() 양성 대조 (6/6) + 픽스처 scratch (저장소 밖) 삭제 + 비한자 덤프 vs 확립 집합 — 4-wave 일관 재확인
10. **venv 경로 prefix 함정**: bare PATH 실패 실증 (본 세션 — 시스템 Python 3.11 ModuleNotFoundError + 파이프 exit-code 마스킹) → backend/.venv/Scripts/*.exe 명시 + exit 코드 명시 캡처 관행 — P8-8 §2 선례
11. **cwd drift 규율**: 병렬 Bash 호출 간 cd 유출 → 명시적 repo-root prefix 관행 — 본 세션 live 인스턴스 (scratch ↔ repo 전이 + shell cwd 리셋 통지)
12. **settlement drift 투명성**: 감사 중 HEAD 이동 (fb3ec6d) → pin 선언 + 인용 표면 무영향 proof + hash pin 보고서 — P9-1 (d) 선례 계승
13. **check-side 오류 투명 기록**: W-Q9 선례 (P8-8 QA 프로브 기대값 오류) → 본 세션 4건 (기대값 반전 / 앵커 off-by-one / 관행 범위 과잉 적용 / placeholder 오탐) — wave 클레임 무귀속 원칙
14. **NC 큐 운용**: routing-only 선례 + wave-scoped 라벨 (P94-NC-*) 충돌 방지 + 코드 접촉 wave 수렴 대상 추적 (NC-B/NC-C/NC-1/drift 7)
15. **QA 게이트 3등급 판정 패턴**: 충족 / 오너 대기 정직 / 조건절 정직 (+ 분할 정직) — P7-10 :198 + :147/:151 선례 계승, Phase 9 5건 적용 (:239 오너 대기 / :231 조건절 / :242 분할 / :230 자산 오너 큐)
16. **템플릿 산출물 무변화 proof**: 누적 diff 경로 분리 (템플릿 경로 0 + README Orca 절 :107 경계) + inventory 12행 "수정·삭제 0" — 공개 준비 wave의 전제 검증 패턴
17. **오너 큐 운용**: 7건 계승 (실엔드포인트 / inventory / 라이선스 / 토큰 / samples/ + 실명 / 템플릿 형식) — 공개 전 액션, wave settlement 기록만 규율

## 12. 오염 스캔 (R-94.10)

- **6-range 스캔**: 감사 8파일 (ONBOARDING / DATA_PRIVACY / LICENSE / CONTRIBUTING / bug / feature / RELEASE / README) — **0 hit** (CJK U+4E00-9FFF / 가나 U+3040-30FF / Cyrillic U+0400-4FF / ZWSP U+200B / Thai U+0E00-07F / Latin-Ext U+1E00-1EFF + invisible 확장 range)
- **양성 대조**: chr() 조립 픽스처 — 6/6 range 검출 (CJK / GANA / CYRILLIC / LATIN-EXT / THAI / ZWSP) — 픽스처 = chat-scratch (저장소 밖), 스캔 후 삭제 + 부재 확인
- **비한자 덤프**: 8파일 전량 확립 집합 exact — ONBOARDING 4종 (§×40 / ·×56 / —×54 / →×23) / README 8종 (확립 4 + box-drawing 4: U+2500×105 / U+2502×29 / U+2514×15 / U+251C×40) / LICENSE pure ASCII (non-ascii 0) / 나머지 5파일 3종 (§/·/—) — settlement 클레임 개수 dump-count 16 checks exact
- **보고서 초안 자기 적발 (ruling 5)**: 초안 스캔 9 hit 적발 — CJK 5 (행 9: U+672C/U+62A5/U+544A "본 보고서" 라인 혼입 + 행 166: U+5904/U+7F6E §10 테이블 헤더) + Cyrillic 4 (행 127: U+0432/U+044B/U+0448/U+0435 — 한국어 "위" 자리 오입력, 유사 형태라 초안 육안 통과) → 전량 한국어 순어 교체 → 재스캔 **최종 0 hit**. 본 보고서 비한자 덤프 = 7종: 확립 4종(§ · — →) + 포매팅 3종(U+00D7 개수 표기 / U+2026 인용 말줄임 / U+2194 방향 표기) — 전량 스캔 range 외 (P9-1 "의도적 포매팅 무해" 선례) — 시각 read-back 재확인 (P8-7 blind-spot 교훈: 스캔 적발형 오염은 육안 대체 불가)
- **시각 read-back**: 비한자 덤프 행별 + 핵심 인용 문자열 read-back (P8-7 교훈 — 스캐너 ASCII blind-spot 계승)
- **U+ 코드포인트 only 기술**: 오염 설명 전량 U+ 형식 — 리터럴 글리프 사용 0

## 13. QA 결정 큐 (W-Q)

- **W-Q1**: P94-NC-1 처분 — QA 권고: 문서-pass 라우팅 (최소 교정안 — "(작성 시점에는 … 같은 wave에서 ISSUE_TEMPLATE/ 추가됨)" 또는 bracket 삭제). 대안: 시점 한정어 허용 / 종결
- **W-Q2**: P94-NC-2 처분 — QA 권고: 종결 또는 문법 프레임 허용 (내용 일치 · 출처 정확 — 단 byte-match 원칙 (§11 항목 4) 기록 의무 동반). 대안: verbatim 복원 (인용 프레임 재구성)
- **W-Q3**: §4.3 adjudication 확인 — QA 권고: 보충 수준 허용 (§8 근거 a-d)
- **W-Q4**: OBS-1 처분 — QA 권고: 종결 + 차기 문서 wave 인용 위생 노트 (DP :152 원문 인용 또는 docstring 출처 명시)
- **W-Q5**: OBS-2 처분 — QA 권고: 포매팅 정규화 선례로 종결 (backtick 등급 — §11 항목 4 동일 등급)
- **W-Q6**: README EOL 이분 표면 (blob LF / worktree CRLF — core.autocrlf=true) — QA 권고: §11 항목 3 records로 계류
- **W-Q7**: check-side 오류 4건 투명 기록 관행 수용 확인 (W-Q9 계승 — §11 항목 13)
- **W-Q8**: Phase 9 체크포인트 실행 시점 — Coordinator 영역 (:37 패턴: §7.10 기록 + §1 상태 갱신 + push 승인 + CI 관측 + 오너 보고서). QA 측 준비 완료

## 14. 오너 큐 (7건 — 계승, 기록만, 신규 추가 없음)

1. 실엔드포인트 검증 (로컬 LLM live — §5 :239 / 작업 :228)
2. 템플릿 산출물 inventory 확정 (12행 — 공개 범위 판단, P9-3 보고서 :112-125)
3. 라이선스 최종 선택 (MIT 제안 vs Apache-2.0 트레이드오프 — P9-2 handoff)
4. GITHUB_TOKEN 실계정 설정 (실 저장소 연결 — ONBOARDING §3)
5. samples/ 샘플 Fixture 전용 자산 신규 (P9-1 기록 — 작업 :230 문서 표면 외)
6. copyright holder 실명 채움 (공개 전 — P9-3 신규, RELEASE §5 등재)
7. 이슈 템플릿 형식 확정 (GitHub UI 관측 후 — P9-3 신규)

## 15. 리스크와 한계

리스크:
- CONTRIBUTING :51-52 bracket — 신규 기여자 혼동 위험 (낮음 — :56에 올바른 경로 존재, 문서-pass 교정 가능)
- 인용 정규화 허용 선례 — 기록 없이 허용 시 byte-match 규율 이완 가능 (완화: NC 라우팅 + §11 항목 4 제도화)
- 베이스라인 수치 시의성 — 코드 wave 발생 시 drift (완화: RELEASE §1 point-in-time 한정어 규율 기존)
- 감사 중 settlement drift — pin 선언 + 무영향 proof 존재; 차기 QA는 pin 재선언 필요
- autocrlf EOL 이분 표면 — 분리 기록 없으면 차기 EOL 감사 오탐 가능 (§11 항목 3 권고 근거 — 본 세션 FAIL#4 인스턴스)
- .env 실내용 존재 (미읽기) — gitignore 커버리지 확인 (.gitignore:6) — 공개 준비 표면은 오너 큐 inventory 항목

한계:
- 실엔드포인트 (:239)는 QA 표면에서 관측 불가 — 오너 대기 정직 분리
- GitHub UI (템플릿 렌더링 / 라벨 동작) 미관측 — 오너 큐 (item 7)
- CI run 미관측 — push 0 (wave 규율) — ci.yml = 내용 정체성 확인만 (:1 헤더 "Phase 0-7: basic CI" — P9-3 클레임 exact)
- 감사 매칭 = flex (행 래핑 허용) — 인용 행 래핑 위치가 원문과 다를 수 있으나 내용 byte-match 등급; 핵심 문자열 시각 read-back 수행
- 감사 스크립트/결과 = chat-scratch (저장소 밖) — 커밋 미포함 (owned-path 규율); 재현 = 동 경로 스크립트 재실행

## 16. 남은 작업

- Coordinator: P9-4 settlement + Phase 9 체크포인트 실행 (:37 패턴 — §7.10 재구성/17항목 기록, §1 상태 갱신, push 승인, CI 관측, 오너 보고서)
- Coordinator: W-Q1~W-Q8 처분 + NC 라우팅 (P94-NC-1/2 — 문서-pass 결정)
- 오너 큐 7건 (공개 전 액션 — §14)
- worker 측: 없음 (본 보고서 = terminal 산출물)

## 17. Read-only proof (exit)

- `git status --porcelain` = 본 보고서 `??` 1행만 — worker_done 직전 검증 (실행 출력 = 태스크 트랜스크립트)
- owned path: `.orca/state/reports/task_3eaf6faea540-qa.md` 1파일 — 코드/문서 편집 0, commit/push 0
- 원격 조작 0 / GitHub 쓰기 0 / push 0 / 파괴 명령 0
- .env 내용 읽기 0 (ls + check-ignore만)
- 저장소 스크립트 실행 0 (예외 = §2 커맨드 계약 8종 범위 — 테스트 실행 관측)
- 오염 픽스처 = chat-scratch (저장소 밖) — 스캔 후 삭제 + 부재 확인.