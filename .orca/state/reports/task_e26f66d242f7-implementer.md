# Phase 0-8: README 개발 퀵스타트 + 개발 실행 문서 (항목 10) — Implementer Report

- Task ID: task_e26f66d242f7
- Dispatch ID: ctx_d317aa722d23
- Report outcome: SUCCEEDED
- Date: 2026-12-21

## Summary

DEVELOPMENT_PLAN Phase 0 작업 10(README 및 개발 실행 문서 작성)에 따라 ① 개발 실행 문서
`docs/DEVELOPMENT.md`(신규, 한국어 본문 — docs 관례)를 작성하고 ② README.md에 개발 퀵스타트
섹션을 삽입했으며 ③ Repository map 트리를 Phase 0 이후 실제 구조로 갱신했다. 문서의 모든
명령·버전·경로는 P0-3/P0-4/P0-5/P0-6/P0-7 보고서, PROJECT_CONTEXT §7.1, `.github/workflows/ci.yml`,
`.env.example` 원문에서 인용했으며 새로 지어낸 사실이 없다 — 명령 계약 8건 표는 P0-6 보고서와
 mechanical diff로 byte-identical임을 검증했다. README 편집은 삽입뿐이다: 기존 섹션 헤더 21건
전부 보존(신규 헤더 1건 추가), 기존 트리의 모든 항목 보존(연결 문자 1줄 변경만 발생 — 아래 §README
편집 범위). git commit/push는 하지 않았다(Coordinator 수행 범위).

### 배치 근거 (별도 문서 vs README 내 섹션 — SCOPE 항목 1 요구)

작업 10 원문(`docs/DEVELOPMENT_PLAN.md:29`)은 "README 및 개발 실행 문서 작성"이다. 두 산출물
(README 갱신 + 개발 실행 문서)을 병렬로 지시하며, 완료 조건은 "개발 명령이 문서화됨"으로 위치를
명시하지 않는다. "개발 실행 문서"가 독립 객체로 연결되어 있고 SCOPE가 "기본 산출물
`docs/DEVELOPMENT.md`(신규)"로 지정했으므로 **별도 문서** 배치로 조정하지 않을 이유가 충분하다:
① 원문의 2-산출물 형태, ② README가 identity+템플릿 이중 구조 263줄로 이미 포화도에 가까워
7개 하위 섹션(환경/부트스트랩×2/계약/DB/CI/Windows)을 넣으면 본래 목적과 섞임, ③ 퀵스타트는
README에 요약+링크로 두면 "클론→요약 명령→DEVELOPMENT.md 링크"라는 SCOPE 3의 요구에 직접 부합.
결론: SCOPE 기본안 그대로 — `docs/DEVELOPMENT.md` 별도 문서 + README 퀵스타트 섹션(요약·링크).

## 작업 10 원문 매핑 (요구 항목 ↔ 문서 위치)

| 요구 (원문/태스크 지정) | 문서 위치 |
|---|---|
| 작업 10 "README … 작성" | `README.md` §개발 퀵스타트(신규, 56–72행) + §Repository map 트리 갱신 |
| 작업 10 "개발 실행 문서 작성" | `docs/DEVELOPMENT.md` (신규, 전체) |
| 완료 조건 "개발 명령이 문서화됨" | `docs/DEVELOPMENT.md` §4 검증 명령 계약(8건+cwd) + §2·§3 실행 명령 + README 퀵스타트 요약 |
| SCOPE (a) 요구 환경 | DEVELOPMENT.md §1 (§7.1 결정 인용) |
| SCOPE (b) 백엔드 부트스트랩+실행 | DEVELOPMENT.md §2 (venv→의존성→.env→uvicorn→health) |
| SCOPE (c) 프론트엔드 부트스트랩+실행 | DEVELOPMENT.md §3 (npm ci→.env→dev→build) |
| SCOPE (d) 검증 명령 계약 표 | DEVELOPMENT.md §4 (P0-6 표 인용 — byte-identical 검증) |
| SCOPE (e) DB/alembic 관례 | DEVELOPMENT.md §5 (루트 기준 경로 해석, `upgrade head`/`current`) |
| SCOPE (f) CI 매핑 요약 | DEVELOPMENT.md §6 (계약 #1–8 ↔ step, P0-7 인용) |
| SCOPE (g) Windows 개발 유의 | DEVELOPMENT.md §7 (종료 관례 — P0-3/P0-5 Risks 인용) |
| README 퀵스타트: 클론→요약→링크 | README.md 56–72행 (6단계 요약 + `docs/DEVELOPMENT.md` 링크) |
| Repository map 신규 파일 등재 확인 | 갱신 필요 판정 → 갱신 (근거 아래 §Repository map 갱신 근거) |

## 인용 출처 목록

| 출처 | 인용 사실 |
|---|---|
| `docs/DEVELOPMENT_PLAN.md` Phase 0 (작업 10 + 완료 조건) | 태스크 원문 근거 |
| `docs/PROJECT_CONTEXT.md` §7.1 | 결정 1(Python 3.13.5, `py -3.13`), 2(Node 26 LTS), 4(pip+venv/npm), 5(ruff 0.17.8), 6(vitest), 7(2패키지 구조), 8(pytest 이연), lockfile 전략 |
| `.orca/state/reports/task_109e9dc86b0f-architect.md` | §7.1이 지정한 버전 매트릭스·호환성 1차 출처 (DEVELOPMENT.md §1 포인터) |
| P0-3 보고서 (`task_7f5e4a7b0972`) | .env.example→.env 복사+키 구조, workspace/ 생성, `py -3.13 -m venv .venv`, `.venv/Scripts/python.exe -m pip install -e ".[dev]"`, uvicorn 기동 명령, `GET /health`→200 `{"status":"ok"}`, Windows 종료 Risks #1 |
| P0-4 보고서 (`task_df0d45aa34c1`) | frontend/.env.example→.env, `npm run dev`→localhost:5173 관측, config.ts fallback, vite `[::1]:5173` IPv6 비고 |
| P0-5 보고서 (`task_765b59034b5e`) | SQLite 상대 경로=저장소 루트 기준(resolve_database_url), alembic=`backend/alembic.ini`+`backend/alembic/`(명령은 backend/에서), `upgrade head`/`current`→`fdd62b51799c (head)`, 빈 baseline 근거, downgrade 파일 미삭제, 종료 관례 Risks #1(런처 stub, 트리 종료 2회 검증) |
| P0-6 보고서 (`task_1acf9e1a4e25`) | §"P0-7용 최종 명령 계약" 표 8건+preamble+참고 3조 (전량 인용), pytest 9.2.0/vitest 5.1.2 실측 |
| P0-7 보고서 (`task_df20fe55a975`) | job/step 매핑, 액션 @v7 조회 근거(2026-12-21), npm 11.21.3/Node 26.15.1 로컬 관측, lockfileVersion 3, cwd 기준 플랫폼 무관 결론, step 이름 관례 |
| `.github/workflows/ci.yml` | workflow 원문 — job/step 이름, trigger, runner, cache 키, python-version/node-version |
| `.env.example`, `frontend/.env.example`, `frontend/package.json` | 키 구조(루트 12키), `VITE_API_BASE_URL` 값, scripts(`dev`/`build`/`lint`/`test`) |
| `.gitignore` | 라인 번호 인용: `:6 .env`, `:20 .venv/`, `:39 *.db`, `:41 workspace/` (git check-ignore 실측 대조) |
| `AGENTS.md` | 안전 규칙(토큰 비노출) — §2의 GITHUB_TOKEN Guidance 근거 |

## README 편집 범위 (추가 줄 수/위치)

`git diff --stat`: **36 insertions(+), 1 deletion(-)** (263행 → 298행).

1. **§개발 퀵스타트 신규 섹션 — 17행 (56–72행)**: `권장 시작 순서` 섹션 끝(구 54행)과
   `기술 스택 초안`(신규 73행) 사이에 삽입. 내용: 도입 2줄(DEVELOPMENT.md 링크 + Windows 관측
   기준 명시) + 6단계 요약 번호 목록(환경 파일 복사 → workspace/ → 백엔드 셋업 → 백엔드 실행+
   health → 프론트엔드 → 검증 계약 표 참조). 기존 행 수정 없음.
2. **§Repository map 트리 갱신 — net +18행**: 기존 ```text 트리 블록 내 삽입만.
   - `.github/`(3행: workflows/ci.yml), `backend/`(6행: pyproject.toml/alembic.ini/alembic/app/tests),
     `frontend/`(8행: package.json/package-lock.json/.env.example/index.html/vite.config.ts/public/src)
     — 기존 디렉터리 알파벳 순서 위치(docs/prompts/scripts가 이미 알파벳 순)에 삽입.
   - `docs/DEVELOPMENT.md` 1행 — docs 목록 끝에 추가(기존 5항목 순서 불변).
   - **유일한 기존 행 변경**: `PROJECT_CONTEXT.md` 행의 연결 문자 `└──`→`├──` (1 deletion +
     1 insertion) — 목록 끝에 항목을 추가할 때 피할 수 없는 변경이며 항목 자체는 불변.
   - 런타임 산출물(.venv/, node_modules/, .env, workspace/, *.db, dist/, egg-info)은 미등재 —
     gitignore 대상이며 기존 트리가 런타임 항목을 등재하지 않은 원칙과 동일.

### Repository map 갱신 근거

기존 트리는 Phase 0 이전 템플릿 구조(AGENTS/README/.env.example/docs/prompts/scripts/.orca)를
반영한다 — P0-3~P0-7에서 생긴 `backend/`, `frontend/`, `.github/`가 없고 본 태스크의
`docs/DEVELOPMENT.md`도 없다. SCOPE 3("기존 트리가 Phase 0 이전 구조를 반영하면 갱신 — 갱신 시
기존 항목 보존") 조건이 충족되어 갱신했다. backend/frontend는 전체 추적 파일(각 17/20여 건)이
아니라 패키지 수준 대표 항목만 등재했다 — map의 목적은 방향 안내이며 전체 목록은 git/각 패키지가
담당한다.

### README 헤더 Before/After (구조 보존 증명)

Before 21건 (전부 보존, 순서 불변) / After 22건 (신규 1건만 추가):

```text
# RepoLens (Repository Intelligence)     ## 핵심 기능
## 설계 원칙                              ## 문서
## 초기 개발 범위                         ## 권장 시작 순서
## 개발 퀵스타트            ← 신규 (56행)  ## 기술 스택 초안
## 데이터 및 개인정보                      ## Orca Development Template — v1.0.1
## Principles                            ## Prerequisites
### Executable resolution                ## Quick start
### Windows PowerShell                   ### macOS / Linux
## First project setup                   ## Operating model
## Repository map                        ## GitHub Template setup
## Important boundaries                  ## Version compatibility
```

identity 섹션(1–68행 영역)과 템플릿 섹션(--- 이후)의 기존 헤더·본문 무수정 — 변경은 위 2곳
삽입뿐이다(`git diff`로 확인: quickstart 블록과 tree 블록 외 hunk 없음).

## Files

- `docs/DEVELOPMENT.md`: 신규 — 개발 실행 문서 전체(§1 요구 환경 ~ §7 Windows 개발 유의 + §인용
  출처 표). 한국어 본문(docs 관례). 모든 명령은 인용 출처 목록의 보고서/원문에서 인용.
- `README.md`: 수정 — §개발 퀵스타트 섹션 삽입(17행) + Repository map 트리 갱신(net +18행).
  기존 섹션/본문 무수정(삽입만).
- `.orca/state/reports/task_e26f66d242f7-implementer.md`: 본 보고서.

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| 명령 계약 표 대조 (문서↔P0-6 원문 mechanical diff) | PASS | `grep -E "^\| [1-8] \|"` 추출 후 `diff` → **TABLE IDENTICAL** (8행 byte-identical) |
| 계약 preamble 인용 대조 | PASS | "모든 명령은 아래 cwd에서 실행하며 exit 0을 기대한다…" — P0-6:27 원문과 동일 문구 (blockquote 인용, 줄바꿈만) |
| 계약 참고 3조 인용 대조 | PASS | Windows 등가 3명령/pytest configfile 비고/vitest run 비고 — P0-6:41–44 원문 인용 (줄바꿈만) |
| 문서 내 bootstrap 명령 ↔ 출처 대조 | PASS | `py -3.13 -m venv .venv`(§7.1#1+P0-3), `.venv/Scripts/python.exe -m pip install -e ".[dev]"`(P0-3 관측), uvicorn 기동 명령(P0-3/P0-5 캡처 헤더), `alembic upgrade head`/`current`(P0-5 캡처②), `npm ci`(계약#5), `npm run dev`→5173(P0-4 관측), `npm run build`=`tsc -b && vite build`(package.json+계약#8) — 전건 인용 출처 확인 |
| CI 매핑 ↔ ci.yml 원문 대조 | PASS | job 이름 2건, step 이름 8건(`Install (command #N: …)` 포함), python-version "3.13"/node-version "26", cache 키 2건, trigger/runner — ci.yml 원문과 대조 일치 |
| README 헤더 보존 | PASS | Before 21건/After 22건 — 위 §헤더 표, 신규는 `## 개발 퀵스타트` 1건뿐 |
| README 기존 구조 무수정 | PASS | `git diff README.md` — hunk 2개(quickstart 삽입, tree 갱신)뿐, 기존 행 삭제 0(연결 문자 1행 제외) |
| 시크릿 예시 없음 | PASS | DEVELOPMENT.md는 .env.example **키 이름만** 인용(값 미기재), `GITHUB_TOKEN`은 비노출 Guidance만 |
| git status 소유 범위 | PASS | `M README.md` + `?? docs/DEVELOPMENT.md` + 본 보고서 ONLY |
| 설계 문서/PROJECT_CONTEXT/AGENTS.md 무수정 | PASS | git status에 docs/ 변경은 신규 DEVELOPMENT.md뿐 — PRD/ARCHITECTURE/DATA_MODEL/DEVELOPMENT_PLAN/PROJECT_CONTEXT/AGENTS.md 무변경 |
| 부트스트랩 순서 재현성 검토 | PASS | 클론→.env 복사(루트+frontend)→workspace/→venv→install→migration→uvicorn→health→npm ci→dev→검증 — P0-3/P0-4/P0-5 실제 실행 순서와 일치, git clone이 빈 디렉터리를 포함하지 않는 사실(workspace/ 직접 생성 안내) 반영 |
| 명령 실측 재실행 | NOT RUN (범위 외) | 태스크 VERIFICATION 명시: 실측 재실행은 P0-9 QA 범위 — 이 태스크는 문서 대조 검증 |

## Acceptance criteria

- [x] 작업 10 요구 항목 전부 문서화 — 위 §작업 10 원문 매핑 표 (원문↔위치)
- [x] 모든 명령이 P0-6 명령 계약과 일치(임의 변형 없음, cwd/venv 호출 형태 포함) — mechanical diff TABLE IDENTICAL + §Verification 대조 행
- [x] 부트스트랩 절차가 실제 재현 가능 순서 — §Verification "부트스트랩 순서 재현성 검토" (P0-3/4/5 실행 순서 준용)
- [x] README 기존 구조 보존(편집은 삽입뿐) + Repository map 갱신 근거 기록 — 헤더 Before/After 표 + §Repository map 갱신 근거
- [x] 시크릿/토큰 예시값 없음 — 키 구조만 인용
- [x] git status 변경분이 README.md + docs/DEVELOPMENT.md + 보고서 내

## Risks and limitations

1. **실측 미검증 명령**: 문서 대조 검증만 수행(태스크 범위) — 문서 속 명령의 실제 재실행 증명은
   P0-9 QA에 잔존. 단, 인용 원문 보고들은 전부 해당 명령의 exit 0 관측을 포함한다.
2. **README §문서 목록 미갱신**: `## 문서`(27–34행) 목록에 DEVELOPMENT.md 링크가 없다 — 태스크
   SCOPE가 "퀵스타트 섹션 + Repository map"으로 한정해 추가하지 않았다(범위 준수). 퀵스타트
   섹션의 링크로 discoverability는 확보됨. 목록 추가 원하면 Coordinator 결정(잔여 업무 참조).
3. **tree 대표 항목 등재**: backend/frontend는 패키지 수준 대표 항목만 — 전체 파일 목록 아님
   (§Repository map 갱신 근거 참조).
4. **플랫폼 관측 편향**: 관측 명령은 Windows 기준(Scripts/ 경로) — DEVELOPMENT.md §1이
   "계약은 cwd 기준 플랫폼 무관(P0-6/P0-7)"을 명시하고 그 외 플랫폼은 venv 실행파일 대체로
   안내한다. 비-Windows 실측 기록은 저장소에 없다(지어내지 않음).
5. **tree 연결 문자 1행 변경**: PROJECT_CONTEXT.md 행의 `└──`→`├──` — 목록 말미 추가의 불가피한
   문법 변경이며 항목 내용 불변.

## Remaining work

- Coordinator: 변경분 커밋(Worker는 commit/push 금지) — `README.md`, `docs/DEVELOPMENT.md`, 본 보고서.
- P0-9 QA: 문서 속 명령 실측 재실행 검증(태스크 VERIFICATION이 이 태스크에서 제외 명시한 범위).
- 제안만 (범위 외, Coordinator 결정): ① README `## 문서` 목록에 `docs/DEVELOPMENT.md` 링크 추가
  (Risks #2), ② DEVELOPMENT.md의 report 인용 경로를 Phase 종료 후 보관 정책에 맞출지 여부.
- 제품 오너 승인 필요 결정: 없음 — 배치 결정(별도 문서+퀵스타트)은 SCOPE 기본안과 원문 매핑으로
  근거를 기록했으므로 이견 시 재조정 가능.