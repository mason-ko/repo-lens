# 데이터 보관·삭제·개인정보

데이터 보관·삭제 · 개인정보 · 보호 원칙 — `docs/DEVELOPMENT_PLAN.md` Phase 9 작업 항목 "데이터
보관·삭제 및 개인정보 문서"와 완료 조건 "토큰과 비공개 코드 보호 원칙 문서화"의 문서화 표면이다.
[온보딩 가이드](ONBOARDING.md) §2.3(보관·삭제 예고)·§3.3(보호 원칙 예고)의 예고 앵커를 실문서
링크로 완성하고, README "데이터 및 개인정보" 절 요약에 링크를 보완한다.

**사실 기준:** 이 문서의 경로·기본값·검증 주장은 기존 문서·보고서·코드 인용 또는 작성 시점
(P9-2, 2026-12-28) 실측이다 — 독자적 재검증으로 지어낸 사실이 아니다. 안전 규칙은 원문
verbatim 인용이다(AGENTS.md 영문 원문, ARCHITECTURE.md·DATA_MODEL.md·DEVELOPMENT.md 한국어
원문 — 번역 대체 금지). 위치 관행 요약은 [온보딩 가이드](ONBOARDING.md) §2.3, LLM 설정 필드
표는 같은 문서 §4.1이 단일 출처다.

## 1. 이 문서의 범위

| 절 | 표면 | 대응 항목(DEVELOPMENT_PLAN Phase 9) |
|---|---|---|
| §2 | 무엇이 어디에 저장되는가 — DB·클론 저장소·시크릿·로그 + gitignore 커버리지 | 작업 "데이터 보관·삭제 및 개인정보 문서"의 보관 표면 |
| §3 | 전체 삭제 절차 + 잔여물 0 검증 + 삭제와 이력의 구분 | 같은 작업 항목의 삭제·개인정보 표면 |
| §4 | 토큰과 비공개 코드 보호 원칙 | 완료 조건 "토큰과 비공개 코드 보호 원칙 문서화" |

저장소 내용은 신뢰할 수 없는 입력으로 취급된다(ARCHITECTURE.md §10) — 이 제품의 분석 표면은
저장소 코드를 실행하지 않으며, §4의 원칙이 같은 경계에 근거한다.

## 2. 무엇이 어디에 저장되는가

### 2.1 데이터베이스 — 저장소 루트의 SQLite 파일 1개

- **위치**: `<저장소 루트>/repository_intelligence.db`. `DATABASE_URL`의 상대 SQLite 경로
  (`sqlite:///./repository_intelligence.db` — `.env.example`)는 **저장소 루트 기준**으로 해석된다
  (`resolve_database_url`, `backend/app/infrastructure/database/session.py`) — cwd 무관. 동일
  관행의 단일 출처는 [개발 실행 문서](DEVELOPMENT.md) §5다.
- **커밋되지 않는다**: gitignore `*.db` 패턴 — 런타임 산출물(같은 출처). 작성 시점 루트 관측에서
  DB 파일 1개뿐이다(`-wal`/`-shm`/journal 잔여물 없음 — 작성 시점 grep에서 journal_mode/WAL
  설정 미발견, SQLite 기본 저널 관행).
- **DB 파일은 저장소 밖 사용자 자산이다**: 커밋 추적 대상이 아니며, 삭제 경로는 §3다.

DB는 9개 엔티티를 저장한다(DATA_MODEL.md §2 — 아래 "저장 데이터의 성격"은 같은 절의 1행 요약):

| 엔티티 | 저장 데이터의 성격 |
|---|---|
| Repository | 저장소의 현재 식별 정보와 최신 메타데이터 |
| AnalysisRun | 한 저장소에 대한 한 번의 분석 실행 |
| RepositoryFact | 정적 분석기가 수집한 구조화된 사실 |
| Evidence | 사실 또는 평가 주장을 뒷받침하는 근거 |
| Evaluation | 평가 항목별 AI 해석 결과 |
| Recommendation | 한 분석 실행에 대한 종합 추천 |
| UserDecision | 사용자가 내린 최종 결정 |
| RepositoryRelation | 두 저장소 간 비교 결과 |
| PromptVersion | 평가 프롬프트 버전 |

- **원본 파일 내용 무제한 복제 없음**: "원본 파일 내용을 무제한 DB에 복제하지 않습니다. 필요한
  발췌만 제한적으로 보관하고 경로·줄 범위·해시를 기록합니다." (DATA_MODEL.md §1) — Evidence의
  `excerpt`는 길이 제한, `content_hash`는 동일성 식별용이다(DATA_MODEL.md §2 Evidence 필드).
- **사실과 해석의 분리**: 분석 결과는 특정 `AnalysisRun`에 귀속되고, 저장소 메타데이터와 분석
  시점별 사실이 분리되며, AI 평가·추천과 사용자 결정이 분리된다(DATA_MODEL.md §1 설계 원칙 —
  저장 데이터 성격의 구조적 근거).

### 2.2 클론 저장소 — workspace/

- **위치**: `<저장소 루트>/workspace/<owner>/<name>`. `REPOSITORY_WORKSPACE=./workspace`
  (`.env.example`); 상대 경로는 저장소 루트 기준 해석(`_resolve_workspace_root`,
  `backend/app/application/services/repository_clone.py` — SQLite URL 해석과 동일 관행, 모듈
  docstring "Workspace root" 조항).
- **클론 URL**: 검증된 세그먼트로 `https://github.com/<owner>/<name>.git` 형태만으로 구성된다
  (`build_clone_url`, `backend/app/infrastructure/git/paths.py`) — API가 제공한 `clone_url`은
  git에 절대 전달하지 않는다(untrusted-input defense, 같은 모듈 docstring).
- **커밋되지 않는다**: gitignore `workspace/` 패턴.

### 2.3 시크릿 — .env

- **루트 `.env`**: `GITHUB_TOKEN`·`LLM_API_KEY` 등 — gitignore `.env` / `.env.*` 패턴 +
  `.env.example` 예외(`!.env.example`). `.env.example` 주석 관행: "Store the token securely;
  do not commit a real token." / "Never commit a real key."
- **`frontend/.env`**: `VITE_API_BASE_URL`(로컬 백엔드 주소 — 시크릿 아님, Vite가 dev/build 시
  읽는다) — 같은 `.env` 패턴 커버리지다.
- **평문 커밋 금지**: "Never expose or commit secrets." (AGENTS.md operating rules 8) — 실 토큰·
  실 키를 저장소 파일·커밋에 남기지 않는다.

### 2.4 로그 — 제품 로그 파일은 생성하지 않는다

- 백엔드 로그는 `logging.basicConfig` 루트 로거(stderr, `backend/app/main.py`) — uvicorn stderr
  관행이며, alembic 로그도 `StreamHandler(sys.stderr)`다(`backend/alembic.ini` console
  handler). 작성 시점 루트 관측에서 `.log` 파일은 없다.
- gitignore에 `*.log` 패턴이 존재한다 — 방어 패턴이며, 제품은 로그 파일을 생성하지 않는다
  (FileHandler 표면 없음 — 작성 시점 grep).
- **로그 내용 규율**: "Never log GitHub tokens or authorization headers." (AGENTS.md 안전) —
  git runner의 stdout/stderr는 스크럽된다(token 값 → `***`,
  `backend/app/infrastructure/git/runner.py`); LLM 클라이언트의 API key는 private 속성으로
  보관되고 로그·예외 메시지에 노출되지 않으며, 파싱 실패 snippet은 절단 + 마스킹된다
  ([개발 실행 문서](DEVELOPMENT.md) §12.2 로깅 규율 — P5-1 관행). 로그는 run id·status·
  reason 코드와 건수만 담는다 — 저장소 내용·토큰·인증 헤더는 절대 미기록(같은 문서 §12.1
  재평가 로그 관행 — P3-4).

### 2.5 gitignore 커버리지

| 패턴(이름 인용 — 행번호 회피) | 보호 대상 |
|---|---|
| `*.db` / `*.sqlite` / `*.sqlite3` | 데이터베이스 파일(§2.1) |
| `workspace/` | 클론 저장소(§2.2) |
| `data/` / `.local/` | 로컬 데이터 디렉터리 |
| `.env` / `.env.*` (+ `!.env.example`) | 시크릿(§2.3) |
| `*.pem` / `*.key` | 키 파일 |
| `*.log` | 로그 파일(제품 미생성 — §2.4) |

§2.1-§2.4의 데이터·시크릿 표면은 전부 위 패턴으로 커버된다 — 커밋 추적 대상이 아니다.
(`.orca/local|cache|tmp` 패턴은 오케스트레이션 런타임 상태 커버 — 제품 데이터와 별개의
템플릿 표면이다.)

## 3. 삭제 절차 (로컬 자산 전체 제거)

제품은 사용자 데이터를 자동 삭제하지 않는다 — "삭제·재분석 시 과거 AnalysisRun과 사용자
결정 이력을 무조건 제거하지 않습니다." (DATA_MODEL.md §4) 제품 API에 삭제 엔드포인트도 없다
(`@router.delete` 0건 — 작성 시점 grep; DELETE_CANDIDATE는 추천·결정 category 이름일 뿐이다).
전체 삭제는 사용자가 실행하는 수동 절차이며, 아래 순서가 정직 순서다.

### 3.1 전체 삭제 (서버 중지 → DB → workspace → .env)

| 단계 | 대상 | 영향 |
|---|---|---|
| 1. 서버 중지 | uvicorn 프로세스(백엔드) | API 사용 불가 — SQLite 파일 잠금 해제 후 DB 삭제가 가능해진다([개발 실행 문서](DEVELOPMENT.md) §7 Windows 프로세스 종료 관례) |
| 2. DB 파일 삭제 | `<저장소 루트>/repository_intelligence.db` | 분석 이력·Evidence·평가·추천·결정 이력 전부 소실 — **복구 불가** |
| 3. `workspace/` 삭제 | `<저장소 루트>/workspace/`(클론 저장소) | 로컬 클론 소실 — 재클론 가능(GitHub 원본은 별도 계정 자산) |
| 4. `.env` 삭제 | 루트 `.env` + `frontend/.env` | 시크릿(토큰·키) 소실 — 재발급 또는 백업에서 복원 |

- 순서 근거: SQLite 파일 잠금 — 서버 중지(1단계)가 DB 삭제(2단계)보다 먼저여야 한다. 3-4단계는
  파일 삭제만으로 완료되며 토큰을 요구하지 않는다 — 시크릿(.env) 정리는 마지막에 수행한다.
- 삭제 대상은 **로컬 파일뿐이다** — GitHub 저장소·원격 데이터에는 영향이 없다(제품은 GitHub
  쓰기를 수행하지 않는다 — §4.4).

### 3.2 alembic `downgrade base`는 DB 파일을 삭제하지 않는다

- "downgrade base는 DB 파일을 삭제하지 않는다(버전 row만 제거 — P0-5 Risks #2)."
  ([개발 실행 문서](DEVELOPMENT.md) §5) — 스키마 되돌리기는 데이터 삭제가 아니다. downgrade
  후에도 DB 파일은 디스크에 남는다; 전체 삭제는 §3.1 절차이다.

### 3.3 잔여물 0 — 외부 저장 표면 검증

**주장**: telemetry·캐시의 외부 저장 없음 — 삭제(§3.1)로 로컬 자산을 완전 제거할 수 있고,
외부 엔드포인트에 남는 제품 데이터 표면은 없다. **작성 시점 검증(정적 grep이며 패킷 수준
관측이 아니다)**:

- 백엔드 네트워크 라이브러리는 `httpx`뿐이다 — `backend/app/infrastructure/github/client.py`
  (GitHub API) + `backend/app/infrastructure/llm/client.py`(LLM 엔드포인트) 2 모듈;
  `requests`/`urllib`/`socket`/`aiohttp` 0 hit.
- 제품 코드에 telemetry·analytics SDK가 없다 — `frontend/package-lock.json`의
  `@opentelemetry/api`는 vitest(테스트 도구)의 optional peer dependency일 뿐이고 `frontend/src`
  에서 import되지 않는다(작성 시점 grep).
- 프론트엔드 네트워크 표면은 `fetch` 1곳이다(`frontend/src/api/http.ts` → `VITE_API_BASE_URL`
  로컬 백엔드); `WebSocket`/`sendBeacon`/`EventSource` 0.
- git CLI 클론·업데이트(`build_clone_url` — github.com 형태)는 GitHub 표면의 일부다. 제품 코드
  파일 쓰기 표면은 DB + `workspace/`다(app 코드에 `mkdir` 1곳 — workspace 디렉터리 생성;
  로그·캐시·임시 파일 쓰기 코드 없음, `tempfile` 사용 0).

**관측 한계**: 위 검증은 작성 시점의 정적 표면 grep이다 — 런타임 패킷 관측이 아니다. 외부
LLM base_url을 사용할 때 엔드포인트 측 보관·로깅 행위는 엔드포인트 구현이 결정한다(미관측 —
§4.2의 노출 의무 참조). GitHub 측 데이터(저장소·토큰 계정)는 사용자 GitHub 계정의 자산이며
제품 삭제 범위 밖이다.

### 3.4 삭제와 이력의 구분 (개인정보 관점)

- **저장 데이터는 로컬 전용이다** — 외부 전송은 기본 금지(§4.2), telemetry·캐시 외부 표면
  없음(§3.3). 따라서 삭제는 로컬 파일 제거로 완결되며, "외부 서비스에 대한 삭제 요청" 표면은
  존재하지 않는다.
- **재분석·결정 변경 시 과거 이력은 삭제되지 않는다**: "사용자 결정은 append-only 이력으로
  보관하는 방식을 권장합니다. 현재 결정은 가장 최근의 유효한 결정으로 조회합니다."
  (DATA_MODEL.md §2 UserDecision) — `record_decision`은 append-only이고 update/delete 경로가
  없다([개발 실행 문서](DEVELOPMENT.md) §13.5). 새 결정 행은 과거 이력을 지우지 않으며, 이력
  전체의 제거는 §3.1(DB 파일 삭제)뿐이다.
- **"Delete" 추천은 GitHub 삭제가 아니다**: DELETE_CANDIDATE는 사용자에게 제시되는 검토 대상
  category일 뿐이다(README 핵심 기능 "Pin / Keep / Improve / Archive / Delete 후보 / Needs
  review 추천") — 결정의 기록은 로컬 DB 쓰기일 뿐 원격 저장소를 삭제하지 않는다(§4.4).

## 4. 보호 원칙 (토큰과 비공개 코드)

### 4.1 토큰 보호

- "Never log GitHub tokens or authorization headers." (AGENTS.md 안전 — 영문 원문)
- "GitHub 토큰은 환경 변수나 OS 보안 저장소 등 안전한 방식으로 관리합니다." / "토큰과 인증
  헤더를 로그에 남기지 않습니다." (ARCHITECTURE.md §10 보안·안전 경계 — 한국어 원문)
- **보관 표면**: `.env`(gitignore — §2.3) + 환경 변수. 평문 커밋·로그 금지(AGENTS.md operating
  rules 8 + 안전 규칙).
- **커넥터 예외 규율**(P1-2 관행): git runner는 stdout/stderr를 스크럽한다(token 값 → `***` —
  `backend/app/infrastructure/git/runner.py`); LLM 클라이언트의 API key는 private 속성으로
  보관되고 예외·로그에 노출되지 않으며, 진단 마스킹 헬퍼(`mask_secret`,
  `backend/app/core/security.py`)는 display-only다([개발 실행 문서](DEVELOPMENT.md) §12.2).
- **사용 표면은 읽기뿐이다**: MVP는 GitHub 쓰기를 금지한다 — 토큰은 저장소 목록 동기화(GitHub
  API 읽기)와 클론(`git clone` 읽기)에만 사용된다([온보딩 가이드](ONBOARDING.md) §3 미러).

### 4.2 비공개 코드 전송 경계

- "Do not transmit private source code to external LLM endpoints unless the user explicitly
  enables it." (AGENTS.md 안전 — 영문 원문)
- "비공개 코드의 외부 전송은 기본 금지입니다." / "외부 LLM 사용 시 전송 대상·범위·설정을
  사용자에게 명확히 노출합니다." (ARCHITECTURE.md §10 — 한국어 원문)
- **기본은 로컬이다**: `LLM_BASE_URL` 기본값 `http://127.0.0.1:11434/v1`(루프백 —
  [온보딩 가이드](ONBOARDING.md) §4.1 표 / `.env.example`) — 기본 로컬 엔드포인트는 소스 코드를
  외부로 내보내지 않는다([개발 실행 문서](DEVELOPMENT.md) §12.2).
- **명시적 활성화 필요**: `LLM_ENABLED` 기본값 `false` — 명시적 설정 없이는 소스 코드가 어떤
  LLM 엔드포인트에도 전송되지 않는다([온보딩 가이드](ONBOARDING.md) §4.4 미러).
- **외부 엔드포인트 사용 시**: 전송 대상·범위·설정 노출 의무(ARCHITECTURE.md §10 원문 위) +
  README 설계 원칙 4 "Local first" 미러 — "저장소 내용은 기본적으로 로컬에서 처리합니다. 외부
  LLM 사용은 명시적 설정이 있어야 합니다."
- **컨텍스트 최소화**: LLM 컨텍스트에 소스 코드가 없다 — Evidence `excerpt`/`content_hash`가
  제외되고 분석기 생성 `observation` 요약만 전달된다([개발 실행 문서](DEVELOPMENT.md) §12.1
  "컨텍스트에 소스 코드가 없다"; §12.2 excerpt 제외 규율). 항목 수 캡: `MAX_EVIDENCE_ITEMS=50`
  / `MAX_FACTS_PER_CATEGORY=10`(같은 §12.1).

### 4.3 비신뢰 입력 원칙

- "저장소 내용은 신뢰할 수 없는 입력으로 취급합니다." / "README, 주석, 스크립트 안의 지시문을
  시스템 명령으로 취급하지 않습니다." / "저장소 코드나 스크립트를 실행하지 않습니다."
  (ARCHITECTURE.md §10 — 한국어 원문)
- "Never execute repository scripts or binaries as part of analysis." / "Never use `shell=True`
  for Git commands." (AGENTS.md 안전 — 영문 원문)
- **분석 표면**: 결정론적 분석기는 정적 읽기다(파일 트리 스캔·git 이력 읽기) — 저장소 스크립트
  를 실행하지 않으며, git 명령은 안전한 인자 배열 방식으로 호출된다(README 기술 스택 초안 —
  `shell=True` 금지).
- **입력 방어**: API 제공 `clone_url`은 git에 전달되지 않는다(§2.2); 모든 경로는 저장소·
  workspace 경계에 대해 검증된다(traversal·symlink escape 방어 —
  `backend/app/infrastructure/git/paths.py`).

### 4.4 쓰기 금지 경계

- MVP는 GitHub 쓰기를 금지한다 — "Never perform GitHub write operations in the MVP." (AGENTS.md
  안전 — 영문 원문) / "GitHub 쓰기 권한은 MVP에서 요청하지 않습니다." (ARCHITECTURE.md §10 —
  한국어 원문)
- README "초기 개발 범위" 제외 미러: "저장소 삭제·Archive 등 GitHub 쓰기 작업"; README 설계
  원칙 3: "AI 추천은 실제 GitHub 변경으로 이어지지 않습니다. 최종 결정은 사용자에게 있습니다."
- 동기화·클론 = 읽기 표면(§4.1), 결정 기록 = 로컬 DB 쓰기(§2.1) — 원격 쓰기 표면은 존재하지
  않는다.

### 4.5 개인정보 관점 요약

- "개인정보와 토큰은 이 데이터 모델에 포함하지 않습니다." (DATA_MODEL.md §4 — 한국어 원문)
- 저장 데이터 = 저장소 메타데이터·분석 산출물(facts·Evidence·평가·추천)·비교 결과·사용자
  결정·프롬프트 버전 — 전부 로컬이다(§2). 외부 전송은 기본 금지(§4.2), telemetry·캐시 외부
  표면 없음(§3.3).
- README "데이터 및 개인정보" 절(요약)이 같은 원칙을 미러한다: "비공개 저장소는 로컬 분석을
  기본값으로 합니다. LLM에 보낼 컨텍스트는 최소화하고, 외부 엔드포인트 사용 시 사용자에게
  전송 범위와 목적을 명확히 표시해야 합니다. GitHub 토큰은 저장소나 로그에 평문으로 남기지
  않습니다."

## 인용 출처

- `AGENTS.md` — operating rules / 안전 규칙(영문 원문 verbatim)
- `docs/ARCHITECTURE.md` — §10 보안·안전 경계(한국어 원문 verbatim)
- `docs/DATA_MODEL.md` — §1 설계 원칙 / §2 주요 엔티티 / §4 구현 시 주의사항
- `docs/DEVELOPMENT.md` — §5 DB·Alembic 관례 / §7 Windows 개발 유의 / §12.1·§12.2 평가
  파이프라인·설정 / §13.5 사용자 결정 서비스
- `docs/DEVELOPMENT_PLAN.md` — Phase 9 작업·완료 조건
- `README.md` — 핵심 기능 / 설계 원칙 / 초기 개발 범위 / 데이터 및 개인정보 / 기술 스택 초안
- `docs/ONBOARDING.md` — §2.2·§2.3(위치 관행) / §3(GitHub 연결·보안 요약) / §4.1·§4.4(LLM
  설정·외부 경계)
- `.env.example` / `frontend/.env.example` / `.gitignore`
- 코드: `backend/app/main.py` / `backend/app/core/config.py` /
  `backend/app/infrastructure/database/session.py` / `backend/app/infrastructure/git/paths.py` /
  `backend/app/infrastructure/git/runner.py` / `backend/app/core/security.py` /
  `backend/app/application/services/repository_clone.py` / `backend/alembic.ini` /
  `frontend/src/api/http.ts`
- 파동 보고서: `.orca/state/reports/task_575ef592b346-implementer.md` (P9-2 — 관측 베이스라인·
  결정 기록)