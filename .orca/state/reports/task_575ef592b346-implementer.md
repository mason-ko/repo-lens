# Phase 9-2 데이터·개인정보 문서 스펙 — 데이터 보관·삭제·개인정보 + 보호 원칙 (wave 2/4) — Implementer Report

- Task ID: task_575ef592b346
- Dispatch ID: ctx_8b0c74ff1fd4
- Report outcome: SUCCEEDED
- Date: 2026-12-28

## Summary

Phase 9 두 번째 wave — 데이터 보관·삭제 및 개인정보 문서(DEVELOPMENT_PLAN Phase 9 작업 항목) +
완료 조건 "토큰과 비공개 코드 보호 원칙 문서화" 표면을 문서화했다. 신규 문서 `docs/DATA_PRIVACY.md`
(261행) 작성 + ONBOARDING §2.3/§3.3 예고 앵커의 실문서 링크 완성(예고 문구 최소 교체) + README
"데이터 및 개인정보" 절 링크 1행 보완. 코드 무접촉 — backend/frontend 전 소스·기존 설계 문서 6종·
.env.example·.gitignore·템플릿 산출물 `git diff HEAD` 0행 실측. 커맨드 계약 전항 독립 실측 —
베이스라인 exact 일치(897+4 / 314·36 / 158 files / 182 modules). commit/push 미수행(Coordinator
영역 — P9-1 선례).

작업 중 HEAD 변화 관측: `af5e839`(시작) → `28fa085`(Coordinator P9-1 settlement — `.orca/state/`
3파일: CURRENT_TASK.md / STATE.md / task_8c89dd2ae4e0 보고서). 인용 표면 전수 diff 0 실측
(README/docs/backend/frontend/.env.example/AGENTS/.gitignore/.github/scripts/prompts) — 문서 인용
무영향(P9-1 drift 관측 패턴과 동일).

## Files

- `docs/DATA_PRIVACY.md`: **신규 261행** (wc -l convention), 순수 LF (CR 바이트 0). 구조: 도입(작업
  항목·완료 조건 표면 + 사실 기준) / §1 이 문서의 범위(표면 매핑 표) / §2 무엇이 어디에 저장되는가
  (2.1 DB 9 엔티티 표 + 2.2 workspace + 2.3 .env + 2.4 로그 + 2.5 gitignore 커버리지 표) / §3 삭제
  절차(3.1 전체 삭제 표 + 3.2 alembic + 3.3 잔여물 0 검증 + 3.4 삭제와 이력) / §4 보호 원칙(4.1
  토큰 + 4.2 전송 경계 + 4.3 비신뢰 입력 + 4.4 쓰기 금지 + 4.5 개인정보 요약) / 인용 출처. 인용
  통계: AGENTS 영문 원문 6종 + ARCHITECTURE 한국어 원문 8종 + DATA_MODEL 한국어 원문 4종(전부
  verbatim + 출처 명시 — Ruling 3) + README 5·DEVELOPMENT.md 2 보조 인용.
- `docs/ONBOARDING.md`: 252 → 253행, numstat **+5/-4**, hunk 2개 — (a) §2.3 예고 문구(2행) → 실문서
  링크(3행, "이 절은 위치 관행 안내다" 프레이밍 보존), (b) §3.3 예고 문구(2행) → §3(삭제 절차)·
  §4(보호 원칙) 앵커 링크(2행). 다른 절 무접촉 — §6 매핑 표 "데이터·개인정보 상세 = P9-2" 셀은
  미수정(Ruling 2 — worker 결정 11 관찰 기록).
- `README.md`: 316 → 318행, numstat **+2/-0**, hunk 1개 — "데이터 및 개인정보" 절(요약 단락 뒤)에
  prose 링크 1행 + markdown 구분 빈행(`---`의 setext heading 오염 방지). 전부 제품 영역(:101-107)
  — Orca 템플릿 절(:109 onward)·퀵스타트 8단계 원문 무접촉.
- 본 보고서: `.orca/state/reports/task_575ef592b346-implementer.md` (신규).

무접촉 증명: `git status` = `M README.md` + `M docs/ONBOARDING.md` + `?? docs/DATA_PRIVACY.md` +
본 보고서뿐. `git diff HEAD --stat -- backend/ frontend/ docs/(설계 6종) .env.example
frontend/.env.example AGENTS.md .gitignore .github/ scripts/ prompts/` = **0행 실측**.
LICENSE·CONTRIBUTING·이슈 템플릿·Docker 미생성 (P9-3 범위).

## 문서 위치 제안과 근거 (Worker 결정 — Ruling 1)

**제안 = `docs/DATA_PRIVACY.md` 단일 신규 파일**. 근거:

1. Ruling 1 — `docs/` 신규 파일 권장 + ONBOARDING 선례 일관(P9-1 `docs/ONBOARDING.md`).
2. 파일명이 작업 항목명과 대응 — "데이터 보관·삭제 및 개인정보 문서" → DATA_PRIVACY(보관·삭제 +
   개인정보). 보호 원칙(:240 완료 조건)은 동일 문서의 §4 핵심 절이다.
3. docs/ 기존 명명 관행 일관(대문자: PRD / ARCHITECTURE / DATA_MODEL / DEVELOPMENT_PLAN /
   PROJECT_CONTEXT / DEVELOPMENT / ONBOARDING).
4. 3 표면은 단일 데이터 생명주기 주제다 — 보관(§2) → 삭제(§3) → 원칙(§4) 체인이고, R-92.3의
   "개인정보 관점 ↔ R-92.4 원칙 상호 참조"(§3.4 ↔ §4.2)가 파일 분리로 파편화된다.
5. 기존 설계 문서 6종 무수정 불변(R-92.1) — 인용만 가능.

## 외부 호출 표면 검증 결과 (Ruling 4 정직 검증 — grep 근거, 작성 시점)

정적 grep 검증이며 패킷 수준 관측이 아니다 — 문서 §3.3에 관측 한계로 기재했다:

| 검증 항목 | 방법 | 결과 |
|---|---|---|
| 백엔드 네트워크 라이브러리 | grep `import requests\|httpx\|urllib\|socket\|aiohttp\|urlopen` (backend/) | `httpx` 2 모듈뿐 — `infrastructure/github/client.py:22` (GitHub API) + `infrastructure/llm/client.py:23` (LLM 엔드포인트). 나머지 0 (테스트 파일 4건은 테스트 더블) |
| telemetry/analytics SDK | grep `telemetry\|analytics\|posthog\|sentry\|track(\|beacon` (-i, 저장소 전수) | 제품 코드 0 — hit는 `.orca/state/STATE.md`(오케스트레이션 산문) + `frontend/package-lock.json`의 `@opentelemetry/api`(vitest optional peer dependency — peerDependenciesMeta optional:true)뿐; `frontend/src` import 0 |
| 프론트엔드 네트워크 표면 | grep `fetch(\|axios\|XMLHttpRequest\|WebSocket\|EventSource\|sendBeacon` (frontend/src) | `fetch` 1곳 — `api/http.ts:96` → `${apiBaseUrl}${path}`(로컬 백엔드). 나머지 0 (`refetch` hit는 쿼리 콜백) |
| 파일 쓰기 표면 | grep `write_text\|write_bytes\|mkdir\|open(w\|open(a)\|tempfile` (backend/app) | `mkdir` 1곳(`repository_clone.py:285` — workspace)뿐; 쓰기·임시 파일 코드 0 — 로그·캐시·임시 파일 쓰기 없음 |
| SQLite 저널 표면 | grep `journal_mode\|WAL\|connect_args` (backend/app) + 루트 관측 | 설정 미발견; 루트 = `repository_intelligence.db` 1파일뿐(`-wal`/`-shm`/journal 잔여물 0, `.log` 파일 0) |
| 삭제 엔드포인트 | grep `@router.delete\|DELETE` (backend/app/api) | `@router.delete` 0건 — DELETE hit는 전부 `DELETE_CANDIDATE` category 문자열 |
| git CLI 클론 표면 | `paths.py` `build_clone_url` (:97-109) | `https://github.com/<owner>/<name>.git` 형태만 — API `clone_url` 미전달(GitHub 표면의 일부) |

결론: 외부 호출 표면 = GitHub API(httpx) + LLM 엔드포인트(httpx — 사용자 활성화 시) + git CLI
(github.com 클론·업데이트). telemetry·analytics·캐시 외부 저장 0 — 위 근거로 문서화(문서 §3.3).

## 로그 표면 정직 확인

- `backend/app/main.py:46` — `logging.basicConfig(level=logging.INFO, format=...)` 루트 로거
  (stderr) — FileHandler 없음.
- `backend/alembic.ini` — console handler `StreamHandler`, `args = (sys.stderr,)`.
- 루트 관측: `.log` 파일 없음. gitignore `*.log` 패턴 존재(방어 패턴).
- → 문서 §2.4 "제품 로그 파일은 생성하지 않는다" — 근거 기반 기재(uvicorn stderr 관행). 로그 내용
  규율 인용: AGENTS.md 안전("Never log GitHub tokens or authorization headers.") + DEVELOPMENT.md
  §12.2 로깅 규율(P5-1 — API key private 속성·snippet 절단+마스킹) + §12.1 재평가 로그 관행
  (P3-4 — run id·status·reason 코드와 건수만).

## 완료 조건 매핑 표 (R-92.5 — P9-1 §6 표 선례; 행번은 작성 시점 앵커, 절명 우선)

| 완료 조건/작업 항목 (DEVELOPMENT_PLAN Phase 9) | 판정 | 문서 앵커 | wave 내 위치 |
|---|---|---|---|
| :240 토큰과 비공개 코드 보호 원칙 문서화 | **충족** — AGENTS 영문 원문 + ARCHITECTURE 한국어 원문 verbatim + 출처 명시; 토큰/전송 경계/비신뢰 입력/쓰기 금지 4 표면 + 개인정보 요약 | DATA_PRIVACY §4(§4.1-§4.4) + §4.5 | P9-2 |
| :229 데이터 보관·삭제 및 개인정보 문서 (작업 항목) | **충족** — 보관(§2: DB 9 엔티티·workspace·.env·로그·gitignore) / 삭제(§3: 절차·alembic·잔여물 0) / 개인정보(§3.4+§4.5: 로컬 전용·append-only 이력 보존) | DATA_PRIVACY 전체 문서 | P9-2 |
| :238 새 사용자가 문서에 따라 실행 가능 (교차 — ONBOARDING 표면 유지) | **본 wave 무영향** — ONBOARDING diff는 §2.3/§3.3 예고 행 2 hunk 한정, §1·§2.1-§2.2·§4·§5 무접촉; README 퀵스타트 8단계 원문 무접촉 | ONBOARDING §2.2 등(유지) | P9-1 표면 |
| :239 로컬 LLM 설정으로 분석 가능 (교차) | **본 wave 무영향** — ONBOARDING §4 무접촉; DATA_PRIVACY §4.2가 동일 경계 인용(루프백 기본·LLM_ENABLED false·excerpt 제외). 실 엔드포인트 연동 검증은 오너 큐 유지 | ONBOARDING §4(유지) | P9-1 표면 / 오너 큐 |

절 → 앵커: 보관 = §2 / 삭제 = §3 / 개인정보 = §3.4·§4.5 / 보호 원칙 = §4.

## 커맨드 계약 실측 (R-92.6 — baseline exact binding, Ruling 5)

| # | 명령 (cwd) | P9-2 실측 | 베이스라인 | 판정 |
|---|---|---|---|---|
| 1 | `pip install -e ".[dev]"` (backend/) | SKIP — pyproject.toml 무변경(`git diff HEAD -- backend/pyproject.toml` 0행) | 선례 계승 (P9-1/P8-7) | ✓ |
| 2 | `ruff check .` (backend/) | "All checks passed!" exit 0 | 클린 | ✓ |
| 3 | `ruff format --check .` (backend/) | "158 files already formatted" | 158 files | **exact** |
| 4 | `pytest` (backend/) | **897 passed, 4 skipped** (30.15s) exit 0 | 897+4 | **exact** |
| 5 | `npm ci` (frontend/) | exit 0 ("found 0 vulnerabilities") | exit 0 | ✓ |
| 6 | `npm run lint` (frontend/) | exit 0 (oxlint) | exit 0 | ✓ |
| 7 | `npm test` (frontend/) | **314 passed · 36 files** (Test Files 36 passed (36) / Tests 314 passed (314)) | 314·36 | **exact** |
| 8 | `npm run build` (frontend/) | exit 0 — **182 modules transformed**, 359.93 kB (115-116ms, 2회 실행) | 182 modules | **exact** |

전항 편차 0 — 문서 wave 코드 무접촉 증명과 정합(Ruling 5 blocking 조건 미발동).

## 오염 스캔 결과 (R-92.7)

- 스캐너: `.orca/tmp/scan_argv.py`(저장소 제공), `PYTHONIOENCODING=utf-8`. Range(코드포인트 참조
  만): CJK U+4E00-U+9FFF, kana U+3040-U+30FF, Cyrillic U+0400-U+04FF, ZWSP U+200B, Thai
  U+0E00-U+0E7F, Latin Extended U+1E00-U+1EFF. Hangul 음절 블록은 제외(스캐너 설계).
- 대상: `docs/DATA_PRIVACY.md` + `docs/ONBOARDING.md` + `README.md`(diff 영역 = 전체 파일 스캔) +
  본 보고서.
- 스캐너 최종: 3파일 각 0 hit / TOTAL 0(교정 후 재확인). 본 보고서: 교정 후 0 hit.
- **생성 손상 적발·교정 — 작성 단계 자기 검토 6건(Edit 4회) + 작성 후 시각 read-back 4건**:
  - 작성 단계(첫 스캐너 실행 이전 자기 검토로 적발): CJK 1건(U+4EA7+U+54C1 2문자 혼입 → 한글
    등가), 한자 1건(U+624B+U+9806+U+5E8F → `절차`), 가나 1건(U+3078+U+306E → `에 대한`), 영문
    어휘 3건(`rooted`/`preceding`/`last` → `근거한다`/`보다 먼저`/`마지막`). CJK·가나 계열은
    스캐너 range 내, 영문 어휘는 blind-spot — 전부 작성 자기 검토에서 적발(스캐너 실행 전 교정).
  - 작성 후 read-back(시각): 조사 누락 1건(`경계 대해` → `경계에 대해`), 표기 일관 1건
    (`telemetry·분석·캐시` → `telemetry·캐시` — 스펙 문구 정합), 인용 절 귀속 2건(§3.1 순서 근거의
    토큰 서술 부정확 → 파일 삭제·토큰 무요구 표현으로 교정; 로그 내용 인용의 절 귀속 정정 — run
    id·status·reason은 §12.1 재평가 로그 관행(P3-4), 로깅 규율은 §12.2(P5-1) 이중 인용으로
    정확화).
  - P8-7 결정 12 / P9-1 교훈 재확인: 스캐너는 CJK·가나를 잡지만 영문 어휘 계열은 blind-spot —
    대형 생성 콘텐츠는 작성 자기 검토 + read-back + 스캐너 + 심볼 덤프 다층 검증 필수.
- Positive control: 6 range chr() 픽스처(U+4E00/U+3040/U+0400/U+200B/U+0E00/U+1E00 — 리터럴 없이
  코드포인트 생성, ASCII U+0041 + Hangul U+AC00 음성 대조 포함) → **6/6 검출**(range당 hit 1,
  음성 대조 0 hit). 픽스처는 저장소 밖 스크래치 디렉터리에서 생성, 사용 후 삭제 + 부재 확인
  (`No such file or directory`). 심볼 덤프 스크립트도 사용 후 삭제.
- 비-Hangul 덤프(blind-spot 확장): `docs/DATA_PRIVACY.md` 비-ASCII·비-Hangul 코드포인트 **4종**
  (§ U+00A7 ×71 / · U+00B7 ×78 / — U+2014 ×87 / → U+2192 ×6) — 확립 4종 집합(ONBOARDING 선례)의
  부분집합 검증 = **집합차 공집합**. ONBOARDING/README 편집본 vs HEAD 심볼 종류 대칭차 =
  **공집합**(ONBOARDING 4종 불변 — § 38→40 / · 50→56 개수 증가만; README 8종 불변 — · 18→22;
  box drawing 4종은 Orca Repository map 기존 심볼로 개수 불변). 전수 Unicode 이름 시각 read-back
  — 의도 기호만.
- 본 보고서 심볼 인벤토리(정직 기록 — 종류 수준): 확립 4종(§/·/—/→) + ×(U+00D7 — 개수 표기,
  DEVELOPMENT.md 확립 집합 기존) + ↔(U+2194 — 상호 참조 표기, DEVELOPMENT.md 기존 심볼 ×15) +
  ✓(U+2713 — 커맨드 계약 판정 열, P9-1 보고서 선례 ×4). 스캐너 6-range 0 hit(이 종들은 스캐너
  설계상 range 밖); 전 종류 선례 확인.
- U+ 인용: 본 보고서와 문서 전부 code-point 텍스트만(리터럴 오염 문자 0).
- 순수 LF: DATA_PRIVACY.md + ONBOARDING.md CR 바이트 0. README.md 작업 사본 CRLF(318/318)는
  **기존 상태** — `git ls-files --eol` = `i/lf w/crlf`(.gitignore도 `w/crlf`), HEAD blob LF,
  커밋 시 git 정규화(numstat +2/-0 불변). Edit는 파일별 줄끝을 보존한다(ONBOARDING LF 보존이
  근거) — 무접촉 영역의 기존 바이트 무변경(worker 결정 10).

## 오너 큐 (본 wave 기록만)

1. **실 로컬 LLM 엔드포인트 연동 검증** (:239 — 오너 대기; P9-1 상속 — 문서 표면 완결, DATA_PRIVACY
   §4.2가 동일 경계 인용).
2. **템플릿 산출물 공개 범위 inventory** (AGENTS.md · .orca/ · prompts/ · README Orca 절 — P9-3).
3. **라이선스 선택** (P9-3 제안 — handoff 소재 아래).
4. **GITHUB_TOKEN 실계정 검증** (상속 — sync/clone 실데이터; 본 wave는 문서 표면).
5. **샘플 Fixture 전용 자산 필요성** (P9-1 결정 4 상속).

## P9-3 handoff (공개 준비 표면 소재)

- **LICENSE 제안 근거**: 현재 LICENSE 파일 없음(루트 관측). Phase 9 제목 = "안정화 및 오픈소스
  공개" + README "GitHub Template setup" 절(템플릿 저장소 공개 의도). 소재: permissive 단일
  라이선스(MIT — 템플릿 생태계 관행) vs Apache-2.0(특허 조항) 트레이드오프; 템플릿 재사용자
  (GitHub Template setup 경로) 고려. 결정 권한 = 오너/P9-3 — 본 wave는 결정 제안하지 않는다.
- **CONTRIBUTING 구조 소재**: 기존 기여 표면 자료 — 개발 환경·실행(ONBOARDING §2 — 8단계 검증),
  명령 계약 8종(DEVELOPMENT.md §검증 명령 계약 — 단일 출처), 테스트 실행 + skip 설명(ONBOARDING
  §5), CI(`.github/workflows/ci.yml` — ubuntu-latest 2 job), 문서 표면(docs/ 6종 + ONBOARDING +
  DATA_PRIVACY). 사람 기여자 흐름(issue → PR → review) 관행 = 저장소 현재 상태 미관측 — P9-3
  결정.
- **이슈 템플릿 형식 소재**: `.github/` 현재 `workflows/`만 존재 — `issues/` 디렉터리·템플릿 부재
  (관측). GitHub bug report form(config.yml) vs markdown 템플릿 선택 = P9-3 결정(GitHub UI
  미관측 — 정직 한계).
- **릴리스 체크리스트 항목 소재**: 명령 계약 8종 exit 0 + 베이스라인 수치(최신 파동 보고서 기준 —
  ONBOARDING §5.1 관행 계승), 문서/코드 인용 drift 점검(절명 우선 관행 — 결정 9), checkpoint
  관행 선례(Phase 8 checkpoint commit `4a496ec` — §7.9 integration decisions 패턴), 버전 호환
  섹션(Orca 템플릿 표면 — README — 템플릿 산출물 inventory 항목 2와 연동).
- **Docker 필요성 평가 재료**: DEVELOPMENT_PLAN :231 "Docker 실행은 필요성이 확인된 경우 추가".
  재료: (a) 현재 저장소에 Dockerfile/compose 없음(관측), (b) 컨테이너화는 DB 파일 + workspace/ +
  .env 볼륨 마운트 필요(local-first 표면 — DATA_PRIVACY §2), (c) 명령 계약은 cwd 기반 플랫폼
  무관(DEVELOPMENT.md 관행), (d) Docker 실행 수요 신호 미관측. 평가 재료 결론 = 필요성 미확인 —
  오너/P9-3 판단.

## Worker decision queue (스펙 후보 전부 기록)

1. **문서 파일명·위치** = `docs/DATA_PRIVACY.md` 단일 신규 — 위 근거 1-5.
2. **절 구조** = §1 범위 / §2 보관(2.1-2.5) / §3 삭제(3.1-3.4) / §4 원칙(4.1-4.5) / 인용 출처 —
   작업 항목 문구 순서(보관·삭제·개인정보 + 보호 원칙 완료 조건) 미러.
3. **로그 표면 서술 방식** = "제품 로그 파일은 생성하지 않는다" 근거 기반(main.py basicConfig→
   stderr + alembic StreamHandler + 루트 .log 관측 부재 + `*.log` 패턴 방어 인용) — uvicorn stderr
   관행 정직 기재(스펙 조건 충족).
4. **외부 호출 검증 grep 범위** = 백엔드 import 표면(httpx/requests/urllib/socket/aiohttp/urlopen)
   + 저장소 전수 telemetry 키워드 + 프론트엔드 네트워크 API(fetch/axios/XMLHttpRequest/WebSocket/
   EventSource/sendBeacon) + 파일 쓰기 표면(mkdir/write_text/write_bytes/open/tempfile) +
   journal_mode/WAL + 삭제 엔드포인트 + git CLI URL 구성 — 근거 표 위.
5. **상호 링크 편집 문구** = 예고 문구 → 실문서 링크 최소 교체(§2.3 "이 절은 위치 관행 안내다"
   프레이밍 보존, §3.3 = §3·§4 앵커 지시). README = prose 1행(절의 합니다체 보존) + 구분 빈행
   (markdown `---` setext 오염 방지).
6. **삭제 절차 순서·형태** = 표(단계/대상/영향) — 스펙 정직 순서 원본 그대로(서버 중지 → DB →
   workspace → .env). 순서 근거 = 하드 제약은 파일 잠금(1→2)뿐, 3-4는 토큰 무요구(read-back에서
   부정확 서술 교정 — worker 결정 표 참조).
7. **9 엔티티 요약 분량** = 표(엔티티/1행 요약 — DATA_MODEL §2 원문 1행 요약), 필드 목록 재게재
   없음(DATA_MODEL 단일 출처).
8. **신규 행수** = 261행 (wc -l) — verbatim 인용(AGENTS 6 + ARCHITECTURE 8 + DATA_MODEL 4 +
   README 5 + DEVELOPMENT.md 2) + 표 3종이 분량의 대부분. ONBOARDING(252행 / 작업 4건) 대비
   적정 비례.
9. **행번호 사용** = 문서 본문은 절명 + 경로/심볼 인용 우선(P9-1 결정 8c/8d 계승 — drift 방지;
   문서 내 코드 행번호 앵커 0개 grep 확인). 행번호는 본 보고서(검증 근거)에만 기록.
10. **README 줄끝** = 작업 사본 CRLF는 기존 상태(`i/lf w/crlf` — .gitignore 동일 패턴; HEAD blob
    LF; 커밋 시 정규화 → numstat +2/-0 불변). 변환하지 않음(무접촉 영역 기존 바이트 무접촉).
    신규 문서 + ONBOARDING = 순수 LF 확인.
11. **ONBOARDING §6 매핑 표 셀**("데이터·개인정보 상세 = P9-2") 무접촉(Ruling 2 — 다른 절
    무접촉) — 셀 문구("상세 = P9-2")는 wave 귀속으로 계속 참이다. 관찰 기록(갱신 원하면
    Coordinator/QA 판단).

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| `ruff check .` / `ruff format --check .` (backend/) | PASS | exit 0 / exit 0 — "All checks passed!" / "158 files already formatted" (baseline exact) |
| `pytest` (전체) | PASS | **897 passed, 4 skipped** (30.15s) — baseline exact |
| `pip install -e ".[dev]"` | SKIP | 선례 — pyproject.toml 무변경(`git diff HEAD -- backend/pyproject.toml` 0행 실측) |
| `npm ci` / `npm run lint` | PASS | exit 0 ("found 0 vulnerabilities") / exit 0 (oxlint) |
| `npm test` | PASS | **314 passed · 36 files** — baseline exact |
| `npm run build` (2회) | PASS | exit 0 — **182 modules transformed**, 359.93 kB (baseline exact) |
| git 경계 | PASS | status = README M + ONBOARDING M + DATA_PRIVACY 신규 + 보고서; 설계 문서 6종/코드/.env.example/.gitignore/.github/scripts/prompts 템플릿 산출물 diff 0행; commit/push 미수행 |
| HEAD drift 검증 | PASS | `af5e839..28fa085` 인용 표면 diff 0행 (settlement는 `.orca/state/` 3파일만) |
| 외부 호출 표면 grep | PASS | 외부 표면 = GitHub API + LLM 엔드포인트 + git CLI뿐 — 근거 표(telemetry·analytics·캐시 0, 삭제 엔드포인트 0, 쓰기 표면 mkdir 1) |
| 오염 스캔 | PASS | 오염 스캔 섹션 — 3파일 0 hit + 보고서 0 hit + positive control 6/6 + 음성 대조 0 + 심볼 덤프 집합차 공집합 + 픽스처·덤프 스크립트 삭제 확인 |
| 디스크 검증 (메모리 교훈 적용) | PASS | 교정 마커 grep on-disk(`근거한다` / `telemetry·캐시의 외부 저장 없음` / `reason 코드와 건수만 담는다` / `경계에 대해 검증된다` 각 1) + 오염 문자열 0(`U+4EA7`계열/`U+624B`계열/`U+3078`계열/rooted/preceding/last grep 0) + wc 261/253/318 + CR 0(DATA_PRIVACY/ONBOARDING) |
| 안전 규칙 | PASS | 시크릿 0 노출(.env 내용 미읽기 — 루트 관측은 파일명만), 저장소 스크립트 실행 0(테스트 실행 = 명령 계약 범위), 외부 LLM 전송 0, GitHub write 0, 파괴 명령 0, push 0 |

## Acceptance criteria

- [x] R-92.1 스코프·owned paths — 신규 문서 1개 + ONBOARDING §2.3/§3.3 최소 상호 링크 + README
  데이터 절 링크 1행 + 보고서 한정; 코드 무접촉(0행 diff 증명); 설계 문서 6종/.env.example/
  .gitignore/LICENSE·CONTRIBUTING·Docker·템플릿 산출물 무수정
- [x] R-92.2 데이터 보관 문서 — DB 1파일(repo-root 관행 인용: resolve_database_url + DEVELOPMENT.md
  §5) + 9 엔티티(DATA_MODEL §2 1행 요약 표) + workspace 관행 + .env 시크릿 + 로그 표면 정직 확인
  + gitignore 커버리지 표(패턴명 인용 — 행번호 회피) + DB = 저장소 밖 사용자 자산
- [x] R-92.3 삭제 문서 — 전체 삭제 절차 표(정직 순서, 단계별 대상·영향 1행) + alembic downgrade
  base 미삭제(DEVELOPMENT.md §5 / P0-5 Risks #2 계승 verbatim) + 잔여물 0 검증(grep 근거 표 +
  관측 한계 기재) + 개인정보 관점(로컬 전용 상호 참조 + append-only 이력 보존 DATA_MODEL §4/§2
  verbatim)
- [x] R-92.4 보호 원칙 문서 — 토큰(AGENTS :104 verbatim + ARCHITECTURE :286-287 + .env gitignore +
  평문 커밋·로그 금지 + 커넥터 예외 규율 P1-2) / 비공개 코드 전송 경계(AGENTS :105 verbatim +
  ARCHITECTURE :288-289 + 루프백 기본 + LLM_ENABLED 명시 활성화 + excerpt/content_hash 제외 —
  DEVELOPMENT.md §12.1/§12.2) / 비신뢰 입력(ARCHITECTURE :290-292 + AGENTS 안전 + 분석 표면 실행
  없음) / 쓰기 금지(README MVP 제외 mirror + ARCHITECTURE :295 + AGENTS :106) — 전부 verbatim +
  출처 명시(Ruling 3)
- [x] R-92.5 완료 조건 매핑 표 — 위 표(:240 충족 앵커 + :229 작업 항목 + :238/:239 교차 무영향
  증명 + 절 → 앵커)
- [x] R-92.6 커맨드 계약 — 8항 독립 실측, baseline exact(897+4 / 314·36 / 158 files / 182
  modules), pip skip 선례 증명(pyproject 0행 diff)
- [x] R-92.7 오염 스캔 — 대상 DATA_PRIVACY + ONBOARDING/README diff 영역 + 보고서; 6-range 0 hit +
  chr() 양성 대조 6/6 + 픽스처 삭제·부재 확인 + 비Hangul 덤프(확립 4종 부분집합 / 편집 파일
  HEAD와의 대칭차 공집합) + 시각 read-back(ASCII/어휘 계열 포함) + U+ code-point-only
- [x] R-92.8 보고서 — 변경 파일 목록(신규 행수 + diff 요약) / 문서 위치 제안 근거 / 외부 호출 표면
  검증 결과(grep 근거) / 로그 표면 정직 확인 / 매핑 표 / 실측값 / 스캔 결과 / worker decision 큐
  / 오너 큐(상속 5건) / P9-3 handoff / risks / remaining work — 본 문서

## Risks and limitations

- **행번호/심볼 drift**: 문서 본문은 절명 + 경로/심볼 인용(결정 9) — 코드 행번호(main.py:46 등)는
  작성 시점이고 본 보고서에만 기록; 이후 drift 시 NC 큐 관행 라우팅.
- **베이스라인 수치 drift**: 커맨드 계약 실측은 point-in-time(P9-2) — 최신 파동 보고서 기준
  (ONBOARDING §5.1 관행 계승).
- **관측 한계**: 외부 호출 검증 = 정적 grep(패킷 관측 아님); LLM 엔드포인트 측 행위 = 미관측(문서
  §3.3 정직 한계); GitHub UI·Linux/macOS 미관측(P9-1 계승).
- **README 작업 사본 CRLF**: 기존 상태(`i/lf w/crlf`) — 커밋 시 정규화로 LF 저장(numstat +2/-0
  불변). 작업 트리의 줄끝 LF 통일 여부는 별도 결정이다(본 wave 무접촉 원칙).
- **미커밋 상태**: 작업 트리 변경 보유 — settlement/commit은 Coordinator 영역(P9-1 선례).
- 프로세스: 생성 손상 6건이 작성 단계 자기 검토에서, 4건이 read-back에서 적발·교정됨 — 스캐너
  단독 검증 불충분(영문 어휘 blind-spot 재확인; P8-7 결정 12 계승).

## Remaining work

- P9-3 wave (라이선스/CONTRIBUTING/이슈 템플릿/릴리스 체크리스트/Docker 평가 — handoff 소재 위
  섹션).
- P9-4 QA 게이트 (read-only — 본 보고서 + DATA_PRIVACY §1 매핑 + ONBOARDING §6 표가 감사 표면).
- 오너 큐 5건 (위 섹션) — Coordinator 이관.
- NC 큐: 본 wave 신규 항목 없음 — P8-7/P9-1 계승 항목(NC-B 유지, NC-C 신규 항목, drift 4영역)
  무변경.

## Worker decision log

| Decision | Rationale |
|---|---|
| 문서 위치 = `docs/DATA_PRIVACY.md` 단일 신규 | Ruling 1 + 작업 항목명 대응 + 명명 관행 + 생명주기 주제 단일(파편화 방지) |
| 절 구조 = 보관/삭제/원칙 3분할 + 범위/인용 출처 | 작업 항목 문구 순서 미러; §3.4 ↔ §4.2 상호 참조 보존 |
| 로그 = "제품 로그 파일 미생성" 근거 기반 기재 | basicConfig/StreamHandler/루트 관측/`*.log` 방어 패턴 — 근거 4건 |
| 삭제 절차 = 표 + 스펙 순서 원본 | 정직 순서 보존; 순서 근거 = 파일 잠금 하드 제약만(정확 서술로 교정) |
| 9 엔티티 = 1행 요약 표 | DATA_MODEL §2 원문 요약; 필드 목록 재게재 없음(단일 출처) |
| gitignore = 패턴명 인용 | 행번호 drift 방지(P9-1 결정 8c 계승) |
| 상호 링크 = 예고 문구 최소 교체 | 예고 정직성 유지(이제 실링크); §2.3 프레이밍 보존 |
| README = prose 1행 + 빈행 | 절 스타일 보존; `---` setext 오염 방지 |
| 행번호 = 문서는 절명, 보고서는 행번호 | 결정 9 — drift 방지(문서 내 코드 행번호 0 확인) |
| README CRLF = 무접촉 | 기존 상태(`i/lf w/crlf`); 커밋 시 정규화 불변 |
| ONBOARDING §6 셀 = 무접촉 + 관찰 기록 | Ruling 2(다른 절 무접촉); 셀 문구는 wave 귀속으로 참 |
| 미커밋 | commit/settlement는 Coordinator 영역(P9-1 선례) |