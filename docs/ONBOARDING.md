# 온보딩 가이드

설치·실행 · GitHub 연결 · 로컬 LLM 설정 · 테스트와 샘플 Fixture — `docs/DEVELOPMENT_PLAN.md`
Phase 9 작업 4건(설치 및 실행 문서 / GitHub 연결 문서 / 로컬 LLM 설정 문서 / 테스트 및 샘플
Fixture)의 신규 사용자 온보딩 표면이다.

**사실 기준:** 이 문서의 명령·경로·기본값은 기존 문서·보고서·코드 인용 또는 작성 시점(P9-1,
2026-12-28) 실측이다 — 독자적 재검증으로 지어낸 사실이 아니다. 퀵스타트 8단계는
README의 Windows 관측 관행 원문이며, Linux/macOS 절차는 §2.4에서 도출 절차(관측 아님)로 명시한다.
검증 명령 계약(8종) 표는 여기에 재게재하지 않는다 — 단일 출처는
[개발 실행 문서](DEVELOPMENT.md) §검증 명령 계약이다.

## 1. 이 도구가 무엇인가

RepoLens는 여러 Git 저장소를 수집·분석하고, 결정론적 코드가 수집한 객관적 근거(Evidence)와 로컬
LLM의 해석을 결합해 Pin / Keep / Improve / Archive / Delete 검토 대상을 제안하는 로컬 우선
(Local-first) 도구이다. 여러 저장소의 기술 스택·의존성·구조를 결정론적으로 비교하고, 사용자의
최종 결정과 변경 이력을 관리한다. **이 도구는 코드 수정 에이전트나 보안 인증 도구가 아니다** —
아래는 MVP 범위에서 제외된다(README "초기 개발 범위" 미러):

- 코드 자동 수정 및 PR 생성
- Sandbox / 자율 Agent 실행
- 저장소 삭제·Archive 등 GitHub 쓰기 작업
- 보안 취약점 탐지나 보안 안전성 보증
- 다중 Agent 오케스트레이션
- 조직 단위 권한·관리 기능

AI 추천은 실제 GitHub 변경으로 이어지지 않는다 — 최종 결정은 사용자에게 있다(README 설계 원칙 3
Human decision). 저장소 내용은 신뢰할 수 없는 입력으로 취급된다(ARCHITECTURE.md 안전 원칙).

## 2. 설치와 실행

### 2.1 선행 조건

| 항목 | 요구 | 비고 |
|---|---|---|
| Python | 3.13.x 라인 | Windows는 `py -3.13` 런처 사용 (PATH의 `python` 미사용) |
| Node.js | 26 LTS 라인 | npm은 Node 동봉 |
| Git CLI | 설치됨 | 제품 클론·업데이트가 git CLI를 호출한다 (`git clone` 등) |

버전 관측값(Python 3.13.5 / Node 26.15.1 / npm 11.21.3)은
[개발 실행 문서](DEVELOPMENT.md) §요구 환경 인용 + P9-1 재실측 일치다.

### 2.2 부트스트랩과 실행 (README 퀵스타트 8단계 검증)

아래 8단계는 README "개발 퀵스타트"의 Windows 관측 관행 원문을 미러한다 — 각 단계의 cwd, 기대
결과, 신규 사용자 보완은 다음과 같다. 모든 명령은 지정 cwd에서 exit 0을 기대한다.

1. **환경 파일 복사** (cwd 저장소 루트): `.env.example` → `.env`,
   `frontend/.env.example` → `frontend/.env`. `.env`는 gitignore 대상(`.gitignore`의 `.env` /
   `.env.*` 패턴 + `.env.example` 예외) — 커밋 금지. 백엔드는 루트 `.env`를 저장소 루트 기준으로
   읽는다(`backend/app/core/config.py`의 `env_file`), 프론트엔드 `.env`는 Vite가 dev/build 시 읽는다.
2. **`workspace/` 생성** (cwd 저장소 루트): 빈 디렉터리 — 클론된 저장소가 여기에 생긴다
   (`REPOSITORY_WORKSPACE=./workspace`; 상대 경로는 저장소 루트 기준 해석 — DB 경로와 동일 관행).
   빈 디렉터리는 git 클론에 포함되지 않으므로 필요한 경우 직접 생성한다.
3. **백엔드 셋업** (cwd `backend/`): `py -3.13 -m venv .venv` → `pip install -e ".[dev]"`
   (venv 활성화 또는 venv 실행파일 직접 호출 — Windows 관측 형태
   `.venv/Scripts/python.exe -m pip install -e ".[dev]"`) → `alembic upgrade head`.
   `alembic current`로 head 적용을 확인한다. DB 파일은 저장소 루트에 생긴다(§2.3).
4. **백엔드 실행** (cwd `backend/`):
   `.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000` →
   `http://127.0.0.1:8000/health`가 HTTP 200 + `{"status":"ok"}`를 반환한다. 서버 종료 절차는
   [개발 실행 문서](DEVELOPMENT.md) §7(Windows 프로세스 종료 관례).
5. **프론트엔드** (cwd `frontend/`): `npm ci`(lockfile 고정 설치) → `npm run dev` →
   `http://localhost:5173/`. API base는 `VITE_API_BASE_URL=http://127.0.0.1:8000`(프론트엔드
   `.env`). Windows 유의: vite dev 서버는 `[::1]:5173`(IPv6 localhost)에 리스닝한다 —
   [개발 실행 문서](DEVELOPMENT.md) §3.
6. **검증**: 명령 계약 8건(백엔드 install/lint/format/test, 프론트 install/lint/test/build —
   전부 exit 0 기대) — [개발 실행 문서](DEVELOPMENT.md) §검증 명령 계약(단일 출처, 여기 재게재
   금지). 작성 시점 관측 베이스라인은 파동 보고서에 기록한다.
7. **첫 동기화** (§3 + README 7단계): `.env`에 `GITHUB_TOKEN` 설정 → 저장소 목록 페이지 동기화
   버튼 또는 `POST /repositories/sync` — [개발 실행 문서](DEVELOPMENT.md) §8.
8. **클론과 분석** (README 8단계): 저장소 목록에서 선택 → 클론 버튼 또는
   `POST /repositories/clone` → `workspace/<owner>/<name>` —
   [개발 실행 문서](DEVELOPMENT.md) §9. 저장소 상세 화면 "분석 실행" 패널의 "재평가 트리거"
   버튼이 분석 run + 평가를 생성한다(LLM 설정 필요 — §4).

### 2.3 데이터가 저장되는 위치

- **DB**: `<저장소 루트>/repository_intelligence.db` — `DATABASE_URL`의 상대 SQLite 경로는
  **저장소 루트 기준**으로 해석된다(cwd 무관). gitignore 대상(`*.db` 패턴).
- **클론 저장소**: `<저장소 루트>/workspace/` (gitignore 대상).
- 보관·삭제와 개인정보의 상세 원칙(엔티티별 저장 데이터·전체 삭제 절차·토큰과 비공개 코드 보호
  원칙)은 [데이터 보관·삭제·개인정보](DATA_PRIVACY.md)에 문서화되어 있다 — 이 절은 위치 관행
  안내다.

### 2.4 크로스 플랫폼 유의 (Windows 관측 / Linux·macOS 도출)

- **Windows**: 위 명령과 기대 결과 전부 관측 관행이다(README / [개발 실행 문서](DEVELOPMENT.md)).
- **Linux/macOS**: **도출 절차이며 이 파동에서 관측하지 않았다** — 실행 결과를 발명하지 않는다.
  도출 근거: [개발 실행 문서](DEVELOPMENT.md) §요구 환경의 "그 외 플랫폼에서는 venv의 해당
  실행파일을 대신 사용" 관행(명령 계약은 cwd 기준이라 플랫폼 무관) + venv 표준 레이아웃.
  - venv 생성: `python3.13 -m venv .venv` (`py` 런처는 Windows 전용)
  - 활성화: `source .venv/bin/activate` (또는 `.venv/bin/python`, `.venv/bin/ruff` 등 직접 호출)
  - uvicorn/pytest/ruff: `.venv/bin/` 실행파일로 동일 명령
  - npm 명령은 동일하다 (Node/npm은 크로스 플랫폼)
- `scripts/bootstrap.ps1` / `bootstrap.sh`는 **템플릿 검증 스크립트**다 (Orca prerequisite 확인 —
  README Orca 템플릿 절이 규정). 제품 설치 스크립트가 아니며 이 문서의 제품 온보딩과 혼동하지
  않는다.

## 3. GitHub 연결

### 3.1 토큰 설정

1. 루트 `.env` 복사(§2.2 1단계) → `.env`에 `GITHUB_TOKEN=<토큰>` 설정.
2. 토큰 발급 위치: GitHub 웹 → Settings → Developer settings → Personal access tokens
   (classic / fine-grained). **읽기 전용 용도로 충분하다**: MVP에서 토큰의 사용 표면은 읽기뿐이다
   — 저장소 목록 동기화(GitHub API 읽기)와 클론(`git clone` 읽기). 제품은 GitHub 쓰기 작업을
   수행하지 않는다(README MVP 제외 "저장소 삭제·Archive 등 GitHub 쓰기 작업" 미러).
3. 정확한 scope 이름과 발급 UI는 발급 시점의 GitHub 공식 문서를 따른다 — 이 문서는 GitHub UI를
   관측하지 않았다(관측 아님). 최소 권한 원칙: 읽기 권한만 부여한다. 비공개 저장소 접근에는
   저장소 읽기 권한(예: classic `repo` scope)이 필요하다.

### 3.2 사용 경로

- **동기화**: 저장소 목록 페이지 동기화 버튼 또는 `POST /repositories/sync` → 토큰 계정의
  저장소 목록을 수집해 저장한다([개발 실행 문서](DEVELOPMENT.md) §8).
- **클론·업데이트**: 저장소 목록에서 선택 → 클론 버튼 또는 `POST /repositories/clone` →
  `workspace/<owner>/<name>` ([개발 실행 문서](DEVELOPMENT.md) §9). 클론 URL은 검증된 세그먼트로
  `https://github.com/<owner>/<name>.git` 형태로만 구성된다 — API가 제공한 `clone_url`은 git에
  절대 전달하지 않는다(신뢰할 수 없는 입력 방어, `backend/app/infrastructure/git/paths.py`).

### 3.3 보안 원칙 (요약)

- **토큰 평문 커밋 금지**: `.env`는 gitignore 대상이다. 실 토큰을 저장소 파일·커밋·로그에 남기지
  않는다 (AGENTS.md 안전: "Never log GitHub tokens or authorization headers.").
- **읽기 작업에만 사용**: MVP는 GitHub 쓰기를 금지한다 — 토큰은 동기화/클론 읽기에만 사용된다.
- **오류·로그 규율**: 커넥터 예외 메시지에 토큰을 싣지 않는다(P1-2 테스트 관행).
- 상세한 데이터 보관·삭제 절차와 토큰·비공개 코드 보호 원칙 = [데이터 보관·삭제·개인정보](DATA_PRIVACY.md)
  §3(삭제 절차)·§4(보호 원칙)에 문서화되어 있다.

## 4. 로컬 LLM 설정

### 4.1 설정 필드 (5종)

`backend/app/core/config.py`의 `Settings`에 선언되어 있다 (아래 기본값 전부 작성 시점 실측).
타입·행번호·`.env` 키 매핑 완전표는 [개발 실행 문서](DEVELOPMENT.md) §12.2 설정(단일 출처)에
있다. 온보딩 관점 요약:

| `.env` 키 | 기본값 | 의미 | 설정 예시 |
|---|---|---|---|
| `LLM_BASE_URL` | `http://127.0.0.1:11434/v1` | OpenAI-compatible 엔드포인트 base URL — 기본값은 Ollama 관행(로컬 루프백) | 기본값 그대로 (로컬) |
| `LLM_API_KEY` | `local` | API 키 — 로컬 추론 서버(Ollama 등)는 빈·플레이스홀더 키 허용, 외부 API는 실 키 필요 | `local` (로컬 관행) |
| `LLM_MODEL` | `""` (빈 문자열) | 엔드포인트가 서빙하는 모델명 — 평가를 쓰려면 설정 필요 | `llama3.1` (`.env.example` 주석 예시) |
| `LLM_TIMEOUT_SECONDS` | `120` | LLM 요청 시간 초과(초) | 기본값 그대로 |
| `LLM_ENABLED` | `false` | LLM 평가 활성화 스위치 — **기본 비활성** | `true` (활성화) |

실 키 커밋 금지와 로컬/외부 키 관행은 `.env.example` 주석 관행이다.

### 4.2 활성화 절차

1. 루트 `.env`에서 `LLM_ENABLED=true` + `LLM_MODEL=<엔드포인트가 서빙하는 모델명>` 설정
   (기본 엔드포인트가 아니면 `LLM_BASE_URL` / `LLM_API_KEY`도 함께).
2. 백엔드 서버를 재시작한다 (설정은 기동 시 루트 `.env`에서 읽는다).
3. 평가·비교 트리거가 사용 가능해진다: 저장소 상세 화면 "재평가 트리거" / 비교 화면 트리거 /
   `POST /repositories/<id>/reevaluation` / `POST /comparisons`.

### 4.3 비활성 시 동작 (기본 상태)

- **기본 비활성**이다 (`LLM_ENABLED=false` — `config.py` 실측). 의도된 기본값이며 오류가 아니다.
- 저장소 동기화·클론·결정 기록·Evidence/추천 조회·화면 탐색은 LLM 없이 동작한다.
- **평가·비교 트리거는 409 + fixed 메시지를 반환한다** (verbatim — API 응답과 화면 트리거 실행
  표시가 이 문자열을 그대로 보여준다):
  - 재평가 트리거: `reevaluation requires llm evaluation to be enabled`
  - 비교 트리거: `comparison requires llm evaluation to be enabled`
  - 활성화됐지만 모델명 미설정: `...requires llm model to be configured` (두 트리거 동일 패턴)
- 결정론적 분석 파이프라인(`run_analysis`)은 설계상 LLM 독립이다("정적 분석은 LLM 없이 동작"
  완료 조건 — 서비스 계층 불변식). 다만 분석 run을 생성하는 제품의 HTTP/UI 트리거(재평가
  트리거)는 LLM 설정으로 게이팅되어 있다 — 비활성 상태에서는 분석·평가 트리거가 열리지 않는다.
- `GET /settings/llm`은 현재 설정을 있는 그대로 표시한다 (`llm_enabled=false`는 유효한 표시
  상태이다).

### 4.4 외부 엔드포인트 경계

- **명시적 활성화 필요**: `LLM_ENABLED` 기본값은 false다 — 명시적 설정 없이는 소스 코드가 어떤
  LLM 엔드포인트에도 전송되지 않는다.
- **기본은 로컬**: 기본 `LLM_BASE_URL`은 `http://127.0.0.1:11434/v1` (루프백)이다 — 기본 로컬
  엔드포인트는 소스 코드를 외부로 내보내지 않는다.
- **외부 엔드포인트 사용 시**: "Do not transmit private source code to external LLM endpoints
  unless the user explicitly enables it." (AGENTS.md 안전) — "비공개 코드의 외부 전송은 기본
  금지입니다. 외부 LLM 사용 시 전송 대상·범위·설정을 사용자에게 명확히 노출합니다."
  (ARCHITECTURE.md 안전 원칙). README 설계 원칙 4(Local first)와 "데이터 및 개인정보" 절이 같은
  원칙을 미러한다.
- **컨텍스트 규율**: LLM에 보내는 컨텍스트는 입력 단계에서 최소화되며 소스 코드 전송은 excerpt
  제외 차단된다 ([개발 실행 문서](DEVELOPMENT.md) §12.1/§12.2 — P5-2 컨텍스트 규율).

### 4.5 검증 상태 (정직 기록)

- **실 로컬 엔드포인트 연동 검증은 미수행이다** — 이 환경에서 로컬 추론 엔드포인트(Ollama 등)가
  연결되어 있지 않다. 이 문서는 설정 표면(필드·기본값·활성화 절차·경계)까지 완결하다.
- 완료 조건 "로컬 LLM 설정으로 분석 가능"(DEVELOPMENT_PLAN Phase 9)은 이 파동의 **문서 표면**
  으로 충족하며, 실 엔드포인트 연동 검증은 오너 큐에 기록한다(파동 보고서 참조).
- LLM 어댑터·평가 파이프라인의 코드 수준 검증(테스트 더블 기반)은 기존 테스트 스위트가 커버한다
  (§5.1) — 실 엔드포인트 연동과는 별개 표면이다.

## 5. 테스트와 샘플 Fixture

### 5.1 테스트 실행

- **백엔드** (cwd `backend/`): `pytest` — P9-1 작성 시점 관측 **897 passed + 4 skipped**.
- **프론트엔드** (cwd `frontend/`): `npm test` (vitest run) — P9-1 작성 시점 관측
  **314 passed · 36 files**.
- 명령과 기대 기준은 [개발 실행 문서](DEVELOPMENT.md) §검증 명령 계약(8건 — exit 0 기대, 단일
  출처)이다. 테스트가 추가되면 수치 베이스라인은 최신 파동 보고서가 기준이다.
- **skip 4건 정직 설명**: symlink를 생성하는 테스트 4건(`test_file_scanner.py` 3건 +
  `test_workspace_paths.py` 1건)은 Windows 개발자 모드 없이 symlink 생성이 거부되어 skip된다 —
  플랫폼 성질이며 제품 결함이 아니다. symlink 생성이 허용되는 플랫폼에서는 이 테스트들이 실행된다
  (도출, 관측 아님).

### 5.2 샘플 Fixture 검증 경로 (실계정 불요)

두 표면이 있다:

1. **테스트 픽스처 (계정·네트워크 불요)**: 백엔드 테스트 스위트는 **합성 픽스처 저장소**로 수집 →
   분석 → Evidence → 평가 전체 흐름을 검증한다 — `backend/tests/analysis_fixtures.py`의 빌더가
   `tmp_path`에 합성 트리 + 실제 로컬 git 저장소를 만든다(P3-3 관행: 네트워크 없음 / 실 토큰 없음
   / 저장소 코드 실행 없음, 고정 신원 `-c` 플래그 + `commit.gpgsign=false`). `pytest`(§5.1) 실행이
   실계정 불요 Fixture 검증 경로다. 프론트엔드 테스트 스위트(36 files)도 동일한 관행이다
   (API 클라이언트·화면·통합 테스트).
2. **Fixture 저장소 (수동, GitHub 기반)**: 제품의 동기화·클론 표면은 GitHub 기반이다 — 동기화는
   토큰 계정의 저장소 목록을 가져오고, 클론은 검증된 세그먼트로 `https://github.com/<owner>/<name>.git`
   를 구성한다(§3.2). 그래서 "실제 GitHub 저장소를 연결하기 전에는 Fixture 저장소로 수집·분석
   흐름을 검증한다"(README 권장 시작 순서 #4)는 것은: 토큰 계정이 접근 가능한 작은 저장소(파일
   몇 개 + 커밋 몇 개면 충분)를 준비 → 동기화 → 클론 → (LLM 활성화 시 §4) 재평가 트리거.
   **임의의 로컬 경로가 아니다** — 클론 URL은 github.com 형태만으로 구성된다(`paths.py`).

### 5.3 CI

`.github/workflows/ci.yml` — 동일한 명령 계약(8건)이 GitHub Actions(`ubuntu-latest`)에서
backend/frontend 2개 병렬 job으로 실행되며, `main` push와 PR에서 트리거된다 — 매핑 표는
[개발 실행 문서](DEVELOPMENT.md) §6 CI 매핑 요약. 과거 파동 기록에서 green 관측.

## 6. 문서 표면 매핑

| 이 문서의 절 | DEVELOPMENT_PLAN Phase 9 작업 항목 | 완료 조건 표면 |
|---|---|---|
| §2 설치와 실행 | 설치 및 실행 문서 | 새 사용자가 문서에 따라 실행 가능 (문서 표면) |
| §3 GitHub 연결 | GitHub 연결 문서 | 같은 조건 (동기화/클론 경로) + 데이터·개인정보 상세 = P9-2 |
| §4 로컬 LLM 설정 | 로컬 LLM 설정 문서 | 로컬 LLM 설정으로 분석 가능 (문서 완결 — 실 엔드포인트 검증은 오너 대기) |
| §5 테스트와 샘플 Fixture | 테스트 및 샘플 Fixture | 핵심 기능 테스트 통과 (기존 스위트 + 실행 문서) |

## 인용 출처

- `README.md` — 개발 퀵스타트 / 초기 개발 범위 / 설계 원칙 / 데이터 및 개인정보 / 권장 시작 순서
- `docs/DEVELOPMENT.md` — §요구 환경 / §2·§3 부트스트랩 / §검증 명령 계약 / §5 DB / §6 CI / §7 Windows 유의 / §8 동기화 / §9 클론 / §12 LLM
- `docs/DEVELOPMENT_PLAN.md` — Phase 9 작업·완료 조건
- `docs/ARCHITECTURE.md` — 안전 원칙
- `AGENTS.md` — 안전 규칙
- 코드: `backend/app/core/config.py` / `backend/app/infrastructure/git/paths.py` /
  `backend/app/api/routes/reevaluation.py` / `comparison.py` / `settings.py` /
  `backend/app/application/services/repository_clone.py` / `repository_discovery.py` /
  `backend/tests/analysis_fixtures.py` / `frontend/src/pages/detailHelpers.ts`
- `.env.example` / `frontend/.env.example` / `.gitignore` / `.github/workflows/ci.yml`
- 파동 보고서: `.orca/state/reports/task_8c89dd2ae4e0-implementer.md` (P9-1 — 관측 베이스라인·결정 기록)