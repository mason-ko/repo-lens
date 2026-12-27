# Phase 9-1 온보딩 문서 wave — docs/ONBOARDING.md 신규 + README 온보딩 영역 보완 (wave 1/4) — Implementer Report

- Task ID: task_8c89dd2ae4e0
- Dispatch ID: ctx_d7ad6b3918e4
- Report outcome: SUCCEEDED
- Date: 2026-12-28

## Summary

Phase 9(안정화 및 오픈소스 공개) 첫 wave — 신규 문서 `docs/ONBOARDING.md`(252행)로 온보딩 4개 작업
표면(설치·실행 :226 / GitHub 연결 :227 / 로컬 LLM 설정 :228 / 테스트·샘플 Fixture :230 — 행번은
작성 시점 DEVELOPMENT_PLAN Phase 9 앵커, 절명 우선)을 문서화하고, README 온보딩 관련 영역 3곳
(문서 목록 링크 / 퀵스타트 도입부+선행 조건 / 8단계 뒤 참고 블록)을 보완했다. 퀵스타트 8단계 원문은
무수정(Ruling 2 Windows 관측 관행 보존), 명령 계약 8종 표는 재게재 없이 DEVELOPMENT.md §검증 명령
계약 인용(Ruling 3 단일 출처). 커맨드 계약 전항 독립 실측 — 베이스라인 exact 일치(897+4 / 314·36 /
158 files / 182 modules). 코드 무접촉 증명: backend/frontend 전 소스·기존 설계 문서 6종·.env.example·
템플릿 산출물 `git diff HEAD` 0. commit/push 미수행(Coordinator 영역 — P8-6/P8-7 선례).

작업 중 HEAD 변화 관측: `4a496ec`(시작) → `5630181`(Coordinator P8-8 settlement — `.orca/state/`
3파일). 인용 표면 전수 diff 0 실측(`4a496ec..5630181` — README/docs/backend/frontend/.env.example/
AGENTS/.gitignore/.github/scripts) — 문서 인용 무영향. 문서 사실 기준 행의 hash 앵커는 제거(날짜
기준으로 전환 — moving hash drift 방지, 결정 8d), hash 사실은 본 보고서에 기록.

## Files

- `docs/ONBOARDING.md`: **신규 252행** (wc -l convention), 순수 LF (CR 바이트 0). 구조: §1 이 도구가
  무엇인가 (진입 경로 단락 + MVP 제외 mirror) / §2 설치와 실행 (2.1 선행 조건·2.2 8단계 검증·2.3
  데이터 위치·2.4 크로스 플랫폼) / §3 GitHub 연결 (토큰 설정·사용 경로·보안 요약) / §4 로컬 LLM
  설정 (5필드 표·활성화·비활성 동작 409 verbatim·외부 경계·검증 상태) / §5 테스트와 Fixture (실행·
  skip 설명·Fixture 경로·CI) / §6 문서 표면 매핑 / 인용 출처.
- `README.md`: 303 → 316행, numstat **+14/-1**, hunk 3개 — (a) 문서 목록에 온보딩 가이드 링크 1행
  (:34), (b) 퀵스타트 도입부 보완 + 선행 조건 행 (+6/-1 — 원문 요약 행에 조항 추가, 8단계 원문
  무접촉), (c) 8단계 뒤 참고 블록 +6 (GitHub 연결 §3 예고 / LLM 비활성 409 §4 예고). 전부 제품
  영역(:31-93) — Orca 템플릿 절(:94 onward) 무수정 (결정 6).
- 본 보고서: `.orca/state/reports/task_8c89dd2ae4e0-implementer.md` (신규).

무접촉 증명: `git status` = `M README.md` + `?? docs/ONBOARDING.md` + 본 보고서뿐. `git diff HEAD
--stat -- backend/ frontend/ docs/(설계 6종) .env.example frontend/.env.example AGENTS.md .orca/
prompts/ scripts/` = **0행 실측** (pyproject.toml 포함 — pip skip 근거). LICENSE·CONTRIBUTING·이슈
템플릿·Docker 미생성 (P9-3 범위).

## 문서 위치 제안과 근거 (Worker 결정 — Ruling 1)

**제안 = 혼합(하이브리드):** 신규 `docs/ONBOARDING.md` 1개 파일(상세 표면) + README 온보딩 영역
보완(링크·요약·예고). 근거:

1. 작업 4건(:226/:227/:228/:230)은 단일 사용자 여정(설치 → 연결 → 설정 → 검증)의 4개 facet이다 —
   4개 파일 분리는 파편화와 README/DEVELOPMENT.md 간 중복을 늘린다.
2. README-only 확장은 공유 README(Orca 템플릿 절 포함)를 비대화시키고 제품 온보딩과 템플릿 내용을
   혼입한다.
3. DEVELOPMENT.md는 이번 wave 무접촉 대상(기존 설계 문서 6종) — 확장 불가, 인용만 가능.
4. 스펙 예시명(`docs/ONBOARDING.md` 등) 그대로 채택 — Coordinator 기대와 정합.
5. 기존 설계 문서 6종 무수정 불변 (R-91.1) — 위 0행 diff로 증명.

## Worker 결정 큐 (스펙 후보 전부 기록)

1. **문서 파일 위치·이름** = `docs/ONBOARDING.md` 단일 신규 (혼합안) — 위 근거 1-5.
2. **퀵스타트 확장 방식** = README 인라인 보완(도입부 조항 + 선행 조건 행 + 8단계 뒤 참고 블록) +
   상세는 ONBOARDING.md §2 분리. 8단계 원문·번호 무변경 (Ruling 2 — Windows 관측 원문 유지·보완).
3. **Linux·macOS 절차 도출 근거 수준** = 절차 수준(실행 결과 아님): DEVELOPMENT.md §요구 환경의
   "그 외 플랫폼에서는 venv의 해당 실행파일을 대신 사용" 관행(명령 계약 cwd 기준 플랫폼 무관 —
   P0-6 결론) + venv 표준 레이아웃(Scripts/ vs bin/). 문서 §2.4에 "도출 절차이며 관측하지 않았다"
   명시. `scripts/bootstrap.*`는 템플릿 검증 스크립트(Orca prerequisite — README Orca 절 규정)임을
   혼동 방지 명시.
4. **Fixture interpretation 범위** = 기존 테스트 픽스처 자산(backend/tests/analysis_fixtures.py —
   P3-3 관행: 네트워크 없음/실 토큰 없음/저장소 코드 실행 없음) + Fixture 저장소 경로 안내.
   **GitHub 기반 정직 기록**: 동기화 = 토큰 계정 저장소 목록(fetch_all_repos), 클론 = 검증된
   세그먼트로 `https://github.com/<owner>/<name>.git`만 구성(paths.py:97-109 — API clone_url 미전달)
   → "Fixture 저장소"는 사용자가 접근 가능한 작은 GitHub 저장소이지 임의 로컬 경로가 아니다.
   신규 픽스처 파일(samples/ 등) 생성은 본 wave 범위 밖 — 오너 큐 후보로 기록.
5. **409 fixed 메시지 인용 방식** = verbatim (code span). 근거: API 응답과 UI 트리거 실행 표시가
   이 문자열을 그대로 노출한다(`detailHelpers.ts:113-119` — 409 → message passthrough, kind='gate'
   실측) — 사용자는 문서와 화면 문자열을 대조해야 한다. model-unset 변형은 공통 꼬리
   (`...requires llm model to be configured`)로 인용.
6. **템플릿 절 무접촉 경계 확인** = README diff hunk 3개 전부 제품 영역(:31-93) — `## Orca
   Development Template` 절(:94 onward)·Prerequisites·Quick start(Orca)·Repository map 등 무수정
   (git diff 실측). AGENTS.md/.orca/prompts 무접촉 (0행 diff).
7. **신규 문서 행수 분량** = 252행 (wc -l) — 4 작업 표면 + 매핑 + 인용 출처; P8-7 §15(305행) 대비
   분량이 적다. 분량 근거: 신규 사용자 완결성(8단계 검증 + 5필드 표 + 409 동작)에 필요한 최소
   표면.
8. **기타 결정**:
   - (a) 베이스라인 수치를 문서 §5.1에 명시하되 "P9-1 작성 시점 관측" 한정어 + "최신 파동 보고서가
     기준" 조항 병기 (drift 방지 — R-91.5의 기대치 요구를 point-in-time 프레이밍으로 충족).
   - (b) `.env.example` 무수정 — 주석 충분(로컬/외부 키 관행, 모델 예시 `llama3.1`, 커밋 금지) —
     갱신 필요 주장 없음 (R-91.1 기록만).
   - (c) `.gitignore` 인용 = 패턴명(`.env`/`*.db`/`workspace/`) 우선, 행번호 회피 (drift 방지).
   - (d) 문서 사실 기준 = 날짜 기준(작업 중 settlement HEAD drift 관측 → hash 앵커 제거; hash는
     본 보고서에 기록).
   - (e) Git CLI 버전 미명시 — 관측 안 함(버전 발명 금지 — AGENTS.md rule 6); "설치됨" 요구 수준만.
   - (f) 토큰 scope 이름 = 예시 수준(classic `repo`) + GitHub 공식 문서 안내 (GitHub UI 관측
     안 함 — 문서 §3.1 정직 한정어).
   - (g) 평가 트리거 게이팅 서술 = 정직 정확화: `run_analysis`는 서비스 불변식 LLM 독립이나 run
     생성 HTTP/UI 트리거(재평가)는 R5 게이트로 LLM 설정 요구 (reevaluation.py:27-29 +
     evaluation_orchestration.py:33-36 인용) — "결정론적 분석은 LLM 불필요"와 "비활성 시 트리거
     409" 두 주장을 모두 누락 없이 서술 (ONBOARDING §4.3).

## 크로스 플랫폼 기준 기록 (Ruling 2)

- **Windows 관측** = 확립 관행 원문 유지: 퀵스타트 8단계(README), 부트스트랩 절차(DEVELOPMENT.md
  §2/§3), 관측 형태(`.venv/Scripts/` 실행파일, `py -3.13` 런처, IPv6 `[::1]:5173` 유의) 전부
  기존 관행 인용 + P9-1 재실측(도구 버전 3종 일치).
- **Linux/macOS** = 도출 절차 + "관측 아님" 명시(문서 §2.4): venv 생성 `python3.13 -m venv .venv`,
  활성화 `source .venv/bin/activate`, 실행파일 `.venv/bin/` 계열, npm 동일. 실행 결과 발명 0.
- bootstrap.ps1/bootstrap.sh = 템플릿 검증 스크립트 정체성 명시 (제품 설치 스크립트 아님).

## 완료 조건 매핑 표 (R-91.6 — P8-7 §15.7 선례)

| 완료 조건 (DEVELOPMENT_PLAN Phase 9, 작성 시점 행번) | 판정 | 문서 앵커 | wave 내 위치 |
|---|---|---|---|
| :238 새 사용자가 문서에 따라 실행 가능 | **문서 표면 충족** — 8단계 cwd/기대결과/보완 완결 + 선행 조건 명시 + 비개발자 진입 단락 + 크로스 플랫폼 정직 기준 | ONBOARDING §1·§2 (+ README 퀵스타트 영역 보완) | P9-1 |
| :239 로컬 LLM 설정으로 분석 가능 | **문서 완결 + 오너 대기 분리** (Ruling 4) — 5필드 표/활성화 절차/비활성 409 동작/외부 경계 문서화; 실 엔드포인트 연동 검증은 미수행(엔드포인트 미연결 — :147/:151/:198 확립 등급 계승) | ONBOARDING §4 (§4.5 검증 상태 정직 기록) | P9-1 문서 표면 / 오너 큐 |
| :241 핵심 기능 테스트 통과 | **충족** — 기존 스위트 P9-1 독립 실측 (pytest 897 passed + 4 skipped / npm test 314 passed · 36 files) + 실행 문서화 (skip 4건 정직 설명, Fixture 경로, CI) | ONBOARDING §5 | P9-1 |

조건별 wave 내 위치: 3건 모두 P9-1(본 wave) — :239 실엔드포인트 검증만 오너 큐 이관.

## 커맨드 계약 실측 (R-91.7 — baseline exact binding, Ruling 5)

| # | 명령 (cwd) | P9-1 실측 | 베이스라인 | 판정 |
|---|---|---|---|---|
| 1 | `pip install -e ".[dev]"` (backend/) | SKIP — pyproject.toml 무변경 (`git diff HEAD -- backend/` 0행) | 선례 계승 (P7-9/P8-7) | ✓ |
| 2 | `ruff check .` (backend/) | "All checks passed!" exit 0 | 클린 | ✓ |
| 3 | `ruff format --check .` (backend/) | "158 files already formatted" | 158 files | **exact** |
| 4 | `pytest` (backend/) | **897 passed, 4 skipped** (40.85s) exit 0 | 897+4 | **exact** |
| 5 | `npm ci` (frontend/) | exit 0 ("found 0 vulnerabilities") | exit 0 | ✓ |
| 6 | `npm run lint` (frontend/) | exit 0 (oxlint) | exit 0 | ✓ |
| 7 | `npm test` (frontend/) | **314 passed · 36 files** (2.61s) exit 0 | 314·36 | **exact** |
| 8 | `npm run build` (frontend/) | exit 0 — **182 modules transformed**, 359.93 kB, 118-149ms (2회 실행) | 182 modules | **exact** |

- skip 4건 실측 확인: `-rs` 서브셋 실행 → `test_file_scanner.py:179/:199/:216` (symlink — Windows
  without developer mode) + `test_workspace_paths.py:135` (동일) = 4건; `test_evidence_coverage.py:670`
  junction fallback은 Windows에서 미발동 (문서 §5.1의 1행 설명과 일치).
- 버전 재실측: Python 3.13.5 / Node v26.15.1 / npm 11.21.3 — DEVELOPMENT.md §요구 환경 관측값과
  일치 (문서 §2.1 인용 근거).
- 전항 편차 0 — 문서 wave 코드 무접촉 증명과 정합 (Ruling 5 blocking 조건 미발동).

## 오너 큐 (본 wave 기록만)

1. **실 로컬 LLM 엔드포인트 연동 검증** (:239 — 오너 대기; 엔드포인트 미연결, 문서 표면은 완결 —
   Ruling 4).
2. **템플릿 산출물 공개 범위 inventory** (AGENTS.md · .orca/ · prompts/ · README Orca 절 — P9-3).
3. **라이선스 선택** (P9-3 제안).
4. **GITHUB_TOKEN 실계정 검증** (상속 — sync/clone 실데이터; 본 wave는 문서 표면).
5. **(신규) 샘플 Fixture 전용 자산** (samples/ 디렉터리 또는 번들 fixture 저장소) 필요성 — 본 wave
   interpretation은 기존 픽스처 자산 + 경로 안내 기록 (결정 4); 필요 주장 시 오너/P9-3 이후 판단.

## P9-2 handoff (데이터 보관·삭제·개인정보 + 보호 원칙 문서 표면 소재)

- **DB 위치 관행**: `<저장소 루트>/repository_intelligence.db` — `resolve_database_url`이 상대 SQLite
  경로를 repo_root 기준 해석 (cwd 무관; DEVELOPMENT.md §5 + P8-1 round-trip 프로브 교훈). ONBOARDING
  §2.3에 안내 + P9-2 예고 명시 — P9-2는 이 앵커에서 직접 연결 가능.
- **workspace 관행**: `repository_clone.py` `_resolve_workspace_root` (:194-199) — 상대 경로 →
  `_REPO_ROOT` anchor (SQLite URL과 동일 관행, :45-48 docstring); gitignore `workspace/`.
- **gitignore 패턴**: `.env` / `.env.*` (+ `!.env.example`) / `*.db` / `workspace/` (패턴명 인용
  관행 — 결정 8c).
- **전송 경계 인용 위치**: AGENTS.md 안전 (:104 "Never log GitHub tokens or authorization headers."
  / :105 "Do not transmit private source code to external LLM endpoints unless the user explicitly
  enables it." — 영문 원문), ARCHITECTURE.md 안전 원칙 (:286-292 불릿 — "비공개 코드의 외부 전송은
  기본 금지입니다" / "전송 대상·범위·설정을 사용자에게 명확히 노출합니다"), README "데이터 및
  개인정보" 절 (4행 요약), DEVELOPMENT.md §12.2 안전 고지 (P5-1 로깅 규율 + P5-2 컨텍스트 규율
  인용 블록).
- **보완 소재**: alembic `downgrade base`는 DB 파일 미삭제 (DEVELOPMENT.md §5 — P0-5 Risks #2
  계승); 결정·변경 이력 = decision 도메인 (DEVELOPMENT.md §13.5 + DATA_MODEL.md); 저장소 내용
  비신뢰 입력 원칙 (ARCHITECTURE.md 안전 원칙 — ONBOARDING §1이 인용).
- **ONBOARDING 예고 앵커**: §2.3 (보관·삭제 상세 = P9-2), §3.3 (보호 원칙 상세 = P9-2) — P9-2
  문서가 이 두 절에서 시작하면 README/ONBOARDING 상호 링크가 완결된다.

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| `ruff check .` / `ruff format --check .` (backend/) | PASS | exit 0 / exit 0 — "158 files already formatted" (baseline exact) |
| `pytest` (전체) | PASS | **897 passed, 4 skipped** (40.85s) — baseline exact |
| `pytest -rs` skip 서브셋 (3파일) | PASS | skip 4건 ident 확인 — file_scanner ×3 + workspace_paths ×1 (symlink, Windows developer mode 부재) |
| `pip install -e ".[dev]"` | SKIP | 선례 — pyproject.toml 무변경 (`git diff HEAD -- backend/` 0행 실측) |
| `npm ci` / `npm run lint` | PASS | exit 0 / exit 0 |
| `npm test` | PASS | **314 passed · 36 files** (2.61s) — baseline exact |
| `npm run build` (2회) | PASS | exit 0 — 182 modules transformed, 359.93 kB (baseline exact) |
| 도구 버전 재실측 | PASS | Python 3.13.5 / Node v26.15.1 / npm 11.21.3 — §요구 환경 관측 일치 |
| git 경계 | PASS | status = README M + ONBOARDING 신규 + 보고서; 설계 문서 6종/코드/.env.example/템플릿 산출물 diff 0행; commit/push 미수행 |
| HEAD drift 검증 | PASS | `4a496ec..5630181` 인용 표면 diff 0 (settlement는 `.orca/state/` 3파일만) |
| 오염 스캔 | PASS | 아래 오염 스캔 섹션 — 6-range 0 hit + positive control 6/6 + 심볼 덤프 집합차 공집합 |
| 디스크 검증 (메모리 교훈 적용) | PASS | grep 마커 (`몇 개 + 커밋` / `활성화됐지만` / `버전 관측값` / `수치 베이스라인` / `문서화되어 있다`) on-disk 확인 + CR 바이트 0 + wc 252/316 |
| 안전 규칙 | PASS | 시크릿 0 노출, 저장소 스크립트 실행 0 (테스트 실행 = 명령 계약 범위), 외부 LLM 전송 0, GitHub write 0, 파괴 명령 0, push 0 |

## Acceptance criteria

- [x] R-91.1 스코프·owned paths — README 온보딩 영역 3 hunk + 신규 문서 1개 + 보고서 한정; 코드
  무접촉 (0행 diff 증명); 설계 문서 6종/.env.example/LICENSE·CONTRIBUTING·Docker·템플릿 산출물
  무수정
- [x] R-91.2 설치·실행 문서 — 8단계 검증·보완 (cwd/기대결과/선행 조건/보완), 크로스 플랫폼 정직
  기준 (결정 3), 명령 계약 인용 (재게재 0), 신규 사용자 진입 단락 (§1 — MVP 제외 mirror)
- [x] R-91.3 GitHub 연결 문서 — 토큰 설정 절차 (발급 위치 + 읽기 전용 scope 안내), 사용 경로
  (sync/clone — README 7-8단계 미러), 보안 1-2행 요약 + P9-2 예고, 읽기 전용 경계 정직 기록
- [x] R-91.4 로컬 LLM 설정 문서 — 5필드 표 (config.py grounding), 활성화 절차, 기본 비활성 +
  409 verbatim 동작, 외부 엔드포인트 경계 (AGENTS/ARCHITECTURE/README mirror), 오너 대기 정직
  기록 (§4.5 — Ruling 4)
- [x] R-91.5 테스트·Fixture 문서 — pytest/npm test 기대치 (+한정어), skip 4건 1행 정직 설명,
  Fixture 검증 경로 (픽스처 관행 + GitHub 기반 안내), CI 1행, interpretation 기록 (결정 4)
- [x] R-91.6 완료 조건 매핑 표 — 위 표 (:238/:239/:241 → 앵커 + wave 내 위치)
- [x] R-91.7 커맨드 계약 — 8항 독립 실측, baseline exact (897+4 / 314·36 / 158 files / 182
  modules), pip skip 선례 증명
- [x] R-91.8 오염 스캔 — 대상 README + ONBOARDING + 보고서; 6-range 0 hit + chr() 양성 대조 6/6 +
  픽스처 삭제·부재 확인 + 비Hangul 덤프 (집합차 공집합) + 시각 read-back + U+ code-point-only
- [x] R-91.9 보고서 — 변경 파일/위치 제안 근거/크로스 플랫폼 기록/매핑 표/실측값/스캔 결과/오너
  큐/P9-2 handoff/risks/remaining work — 본 문서

## Risks and limitations

- **행번호/hash drift**: 문서는 절명+날짜 기준 (결정 8c/8d) — 코드 앵커 (paths.py 등)는 작성 시점;
  이후 drift 시 NC 큐 관행 라우팅.
- **베이스라인 수치 drift**: §5.1 수치는 point-in-time 한정어 + 보고서 우선 조항 — 테스트 추가
  wave에서 문서 갱신 필요 시 그 wave의 책임.
- **관측 한계**: GitHub UI/scope·Linux/macOS·실 LLM 엔드포인트 미관측 — 문서 내 정직 한정어로
  처리 (발명 0).
- **미커밋 상태**: 작업 트리 변경 보유 — settlement/commit은 Coordinator 영역.
- 프로세스: 생성 손상 14건(CJK 10 + ASCII/어휘 4)이 초안에서 적발·교정됨 (오염 스캔 섹션) — 대형
  생성 콘텐츠는 read-back 없으면 재발 가능 (P8-7 결정 12 교훈 재확인).

## Remaining work

- P9-2 wave (데이터 보관·삭제·개인정보 + 보호 원칙 — :229/:240; handoff 소재 위 섹션 참조).
- P9-3 wave (라이선스/CONTRIBUTING/이슈 템플릿/릴리스 체크리스트/Docker 평가 — :231-235/:242).
- P9-4 QA 게이트 (read-only — 본 보고서 + ONBOARDING §6 매핑 표가 감사 표면).
- 오너 큐 5건 (위 섹션) — Coordinator 이관.
- NC 큐: 본 wave 신규 항목 없음 — P8-7 계승 항목 (NC-B 유지, NC-C 신규 항목, drift 4영역) 무변경.

## Worker decision log

| Decision | Rationale |
|---|---|
| 문서 위치 = ONBOARDING.md 단일 + README 보완 (혼합) | 사용자 여정 4 facet; 4분리 파편화; README-only는 템플릿 절 혼입 (근거 1-5) |
| 퀵스타트 = 인라인 보완 + 상세 분리 | 8단계 원문 보존 (Ruling 2), 번호 무재할당 |
| Linux/macOS = 절차 수준 도출 + 관측 아님 명시 | Ruling 2 — 실행 결과 발명 금지 |
| Fixture = 기존 자산 + GitHub 기반 경로 안내 | 코드 사실 (fetch_all_repos / build_clone_url) — 로컬 경로 클론 표면 없음 정직 기록 |
| 409 메시지 = verbatim | UI passthrough 실측 (detailHelpers.ts:113-119) — 화면 대조 필요 |
| 템플릿 절 = 무접촉 확인 | diff hunk 3개 전부 제품 영역 (:31-93) |
| 분량 = 252행 | 완결성 최소 표면; P8-7 §15 (305행) 대비 적음 |
| 베이스라인 수치 = point-in-time 한정어 | drift 방지 + R-91.5 기대치 요구 충족 |
| .env.example 무수정 | 주석 충분 — 갱신 주장 없음 (R-91.1 기록만) |
| gitignore = 패턴명 인용 | 행번호 drift 방지 (Ruling 3 정션) |
| 문서 hash 앵커 제거 → 날짜 기준 | 작업 중 settlement drift 관측 — 인용 표면 diff 0 검증으로 무영향 확인 |
| Git CLI 버전 미명시 | 관측 안 함 — 버전 발명 금지 (AGENTS.md rule 6) |
| scope 이름 = 예시 + 공식 문서 안내 | GitHub UI 관측 안 함 — 정직 한정어 |
| 미커밋 | commit/settlement는 Coordinator 영역 (P8-6/P8-7 선례) |

## 오염 스캔

- 스캐너: `.orca/tmp/scan_argv.py` (저장소 제공 — task 승인), `PYTHONIOENCODING=utf-8` (cp949
  크래시 교훈).
- Range (코드포인트 참조만): CJK U+4E00-U+9FFF, kana U+3040-U+30FF, Cyrillic U+0400-U+04FF, ZWSP
  U+200B, Thai U+0E00-U+0E7F, Latin Extended U+1E00-U+1EFF. Hangul 음절 블록 (U+AC00-U+D7A3 등)은
  합법 문서 어휘 — 제외 (스캐너 설계).
- 대상: `README.md` + `docs/ONBOARDING.md` + 본 보고서.
- 6-range 스캔 최종: README 0 hit / ONBOARDING 교정 후 0 hit / 본 보고서 교정 후 0 hit.
- **생성 손상 적발·교정 (시각 read-back + 스캐너) — 총 14건**:
  - 스캐너 적발 CJK 10건: ONBOARDING 초안 5건 (U+4F46 ×1 :165 "활성화" 절, U+6570 ×2 + U+4E2A ×2
    :223 Fixture 경로 행) → 한글 등가("활성화됐지만" / "몇 개")로 교정. 본 보고서 초안 5건
    (U+4E2A + U+5DE5 + U+4F5C :10 Summary 행, U+5B9E + U+6D4B :77 결정 6 행) → 한글 등가
    ("4개 작업" / "실측")으로 교정.
  - 시각 검토 적발 ASCII/어휘 계열 4건 (스캐너 사각지대 — blind-spot): ONBOARDING 선행 조건 행
    선두 공백 1건 (:41), 목록 continuation indentation 1건 (:223 — 2→3 space), README 참고 블록
    영단어 혼입 1건 ("documentation" → "문서화"), 본 보고서 영단어 혼입 1건 ("모두" 뒤 English
    형용사 → "두 주장을 모두 누락 없이") — 전부 교정 + on-disk grep 마커 검증.
  - P8-7 결정 12 교훈 재확인: 스캐너는 CJK 10건만 잡았고 ASCII/어휘 계열 4건은 시각 read-back이
    잡았다 — 대형 생성 콘텐츠는 양쪽 검증 모두 필수.
- Positive control: 6 range chr() 픽스처 (U+4E00/U+3042/U+0401/U+200B/U+0E01/U+1E01 — 리터럴 없이
  코드포인트 생성, ASCII U+0041 + Hangul U+AC00 음성 대조 포함) → **6/6 검출** (range당 hit 1,
  음성 대조 0 hit). 픽스처는 저장소 밖 스크래치 디렉터리에서 생성, 사용 후 삭제 + 부재 확인
  (`No such file or directory`). 심볼 덤프 스크립트도 사용 후 삭제.
- 비-Hangul 덤프 (blind-spot 확장): ONBOARDING.md 비-ASCII·비-Hangul 코드포인트 **4종** (§ U+00A7
  ×38 / · U+00B7 ×50 / — U+2014 ×54 / → U+2192 ×23) — 확립 집합 (DEVELOPMENT.md + README@HEAD의
  23종)의 부분집합, 집합차 스크립트 재확인 = **공집합**. README 편집 후 8종도 ⊆ 확립 (box drawing
  4종은 Orca Repository map 기존 심볼). 전수 Unicode 이름 시각 read-back — 의도 기호만.
- U+ 인용: 본 보고서와 문서 전부 code-point 텍스트만 (리터럴 오염 문자 0).
- 순수 LF: ONBOARDING.md CR 바이트 0 확인.