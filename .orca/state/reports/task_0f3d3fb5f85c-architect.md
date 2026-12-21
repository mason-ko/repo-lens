# 기존 저장소 조사 — 구조, 상태, 충돌 후보 분석 — Architect Report

- Task ID: task_0f3d3fb5f85c
- Dispatch ID: ctx_905f5741fa00
- Report outcome: SUCCEEDED
- Date: 2026-12-21

## Summary

저장소 전체(읽기 전용)를 조사하여 디렉터리 트리, 파일별 목적·병합 관련 사실, Git 상태,
충돌 후보별 병합 지침, 보존 목록을 기록하였다. 저장소는 소스 코드 없는 오케스트레이션
템플릿 스켈레톤 상태다(커밋 3개, HEAD af53d96).

주요 발견:

1. **Git 상태가 태스크 CONTEXT의 서술과 다름**: untracked ZIP 외에 ` M .orca/state/STATE.md`,
   ` M .orca/state/CURRENT_TASK.md` 2개가 수정 상태로 표시된다. diff 확인 결과 이는
   Coordinator가 Wave 1 디스패치 시 기록한 오케스트레이션 런타임 업데이트(프로젝트명
   RepoLens, 진행 상태, 현재 Task 정보)이며 **사용자 코드/문서 변경은 아니다**. 배치
   워커는 이 2개 파일을 "보존해야 할 사용자 변경"으로 오인하지 말고, 또한 스스로 수정
   대상으로도 취급하지 말 것(Coordinator 소유 라이브 상태).
2. `.gitignore`에 `!.env.example` 네게이션 규칙이 **이미 존재**하므로 신규 추가 예정인
   `.env.example`은 별도 ignore 규칙 없이도 추적 대상이 된다.
3. `docs/`에는 `PROJECT_CONTEXT.md` 하나뿐이며, 배치 잠정안의 `docs/PRD.md` 등은 전부
   신규 파일이다. `prompts/` 디렉터리도 존재하지 않아 신규 생성이다.
4. Git이 state 파일들에 대해 LF→CRLF 변환 경고를 출력한다(줄바꿈 설정 존재). 배치
   워커가 파일 작성 시 줄바꿈을 주의할 것.

## Files

### 1. 디렉터리 트리 인벤토리 (`.git` 내부 제외, `find . -path ./.git -prune -o -print | sort` 출력)

```text
.
├── .gitignore
├── .orca/
│   ├── COORDINATOR.md
│   ├── ORCHESTRATION.md
│   ├── START_HERE.md
│   ├── local/                          # gitignored
│   │   └── run.md
│   ├── protocols/
│   │   ├── REPORT_PROTOCOL.md
│   │   └── TASK_PROTOCOL.md
│   ├── state/
│   │   ├── CURRENT_TASK.md             # 수정됨 (Coordinator 런타임 갱신)
│   │   ├── STATE.md                    # 수정됨 (Coordinator 런타임 갱신)
│   │   └── reports/
│   │       └── .gitkeep
│   ├── tmp/                            # gitignored
│   │   ├── spec-repo-investigation.md
│   │   └── spec-zip-investigation.md
│   └── workers/
│       ├── ARCHITECT.md
│       ├── IMPLEMENTER.md
│       ├── INTEGRATOR.md
│       └── QA_REVIEWER.md
├── AGENTS.md
├── README.md
├── docs/
│   └── PROJECT_CONTEXT.md
├── repository-intelligence-project.zip # untracked, 19,740 bytes
└── scripts/
    ├── bootstrap.ps1
    └── bootstrap.sh
```

tracked 파일(=Git이 관리)과 위 트리의 대조: `.orca/local/run.md`, `.orca/tmp/*`는
`.gitignore`로 제외된 머신 로컬 파일이고, 나머지 전부는 tracked 상태이다. src/,
테스트, CI 설정, 패키지 매니페스트, CLAUDE.md, .env/.env.example은 **어느 것도
존재하지 않는다** — 순수 템플릿 스켈레톤.

### 2. 파일별 목적 요약 + 병합 관련 사실

| 파일 | 목적 | 병합 관련 사실 |
|---|---|---|
| `README.md` (186줄) | 템플릿 README "Orca Development Template — v1.0.1". 섹션: H1 소개(+Orca 전제조건 인용블록, v1.0.1 노트) → Principles → Prerequisites(+Executable resolution) → Quick start(Windows/macOS-Linux, bootstrap 설명, Coordinator 프롬프트) → First project setup → Operating model(ASCII 다이어그램) → **Repository map(텍스트 트리)** → GitHub Template setup → Important boundaries → Version compatibility | RepoLens 병합 시: 프로젝트 정체성 섹션 추가(상단 부근), **Repository map의 트리 갱신 필수**(신규 docs/*.md, prompts/ 반영하지 않으면 stale), 템플릿/오케스트레이션 섹션은 Orca 운영 문서이므로 보존. product README로 통째 교체 시 템플릿 운영 문서 유실 — 배치 계획의 "병합"이 이 방식을 전제 |
| `AGENTS.md` (37줄) | 저장소 전역 에이전트 규칙. 섹션 3개: Operating rules(8개 번호 규칙 — Orca 프로토콜 준수, Coordinator 소유권, fresh session, 범위 준수, 비밀 금지 등), Worker boundaries(5개 불릿 — 스코프, ask, worker_done 1회, 미실행 테스트 금지), Technology neutrality("템플릿은 스택 강제 안 함, docs/PROJECT_CONTEXT.md 준수") | 전 섹션이 `.orca/START_HERE.md`·`ORCHESTRATION.md`가 참조하는 프로토콜 문서 — **통째 교체 금지, 모든 기존 규칙 보존**. RepoLens 규칙은 신규 섹션 추가로 병합. Tech neutrality 섹션의 "스택 미확정" 서술은 PROJECT_CONTEXT.md에 스택이 기록되면 조정 대상(문구 자체는 PROJECT_CONTEXT 참조 방식이라 유지 가능) |
| `.gitignore` (16줄) | 규칙 2그룹 — Local/runtime: `.orca/local/`, `.orca/cache/`, `.orca/tmp/`, `.orca/*.local.md`, `.env`, `.env.*`, **`!.env.example`**, `*.log` / OS/editor: `.DS_Store`, `Thumbs.db`, `.idea/`, `.vscode/` | 배치 계획의 "규칙 추가"는 **append-only**: 기존 그룹·주석 보존, 새 규칙(스택 결정 시 빌드 산출물 등)은 새 주석 그룹으로 추가. `.env.example`용 네게이션은 이미 존재하므로 중복 추가 불필요. `repository-intelligence-project.zip`은 ignore 대상 아님(현재 untracked) |
| `docs/PROJECT_CONTEXT.md` (57줄) | 템플릿 starter. 헤더 노트 "Replace this starter content". §1 Project identity(Name/Desc/Phase/Owner 전부 TODO), §2 Goal and users(TODO), §3 Scope(TODO), §4 Constraints(Technology decisions: "Undecided / TODO"), §5 Acceptance expectations(**실제 내용 있음** — 일반적 승인 기준 4개 불릿), §6 Project-specific references(Architecture/Requirements/Design/External 전부 TODO), §7 Decisions(빈 테이블, YYYY-MM-DD TODO 행) | STATE.md가 "템플릿 TODO는 문서 적재 Phase C에서 채움"으로 명시 — 배치 워커가 ZIP 문서 내용으로 §1~§4·§6을 채우고 §7에 결정 기록. §5는 보존. §6의 Architecture/Requirements TODO가 신규 `docs/ARCHITECTURE.md`, `docs/PRD.md` 링크의 자연스러운 위치 |
| `scripts/bootstrap.ps1` (53줄) | PowerShell 부트스트랩: Orca 실행파일 해석(ORCA_CLI_COMMAND → Windows에서는 bare `orca`), `orca status --json` 검증, 필수 3파일(`docs/PROJECT_CONTEXT.md`, `.orca/state/STATE.md`, `.orca/state/CURRENT_TASK.md`) 존재 확인. `-SkipOrcaCheck` 스위치. 파일 생성 안 함, 검증만 | 검증 대상 3파일이 배치로 이동/삭제되지 않으면 그대로 유효. 신규 파일 검증 추가는 선택 사항(범위 밖) |
| `scripts/bootstrap.sh` (66줄) | bash 등가 스크립트: 안전한 실행파일 해석(ORCA_CLI_COMMAND → orca-ide → Linux에서는 bare `orca` 거부[GNOME screen reader 충돌] → macOS는 orca), 동일한 status/3파일 검증 | 위와 동일 |
| `repository-intelligence-project.zip` | RepoLens 설계 문서 원본(병렬 ZIP 조사 태스크의 대상). 19,740 bytes, untracked | `.gitignore`가 잡지 않으므로 커밋 여부는 Coordinator 결정 사항(추출 후 커밋 vs 삭제) — 본 조사 범위 밖 오픈 아이템 |

### 3. Git 상태 (명령 출력 그대로 기록)

`git status --short --branch`:

```text
## main...origin/main
 M .orca/state/CURRENT_TASK.md
 M .orca/state/STATE.md
?? repository-intelligence-project.zip
```

`git log --oneline -5` (저장소 전체 커밋 3개):

```text
af53d96 fix: resolve worker recovery and settlement protocol conflicts
573ca96 v1.0.1: correct Orca orchestration protocol against installed CLI
eca49c1 Initial commit: Orca-based multi-agent development template
```

- 브랜치 `main`은 `origin/main`을 추적하며 ahead/behind 표기 없음(동기 상태).
- 수정 2파일의 `git diff` 확인 결과: CURRENT_TASK.md는 Wave 1 Task/Dispatch 정보
  기록, STATE.md는 RepoLens 프로젝트명·목적·마일스톤·Active work 기록을 담은
  Coordinator 런타임 갱신이다. **사용자 소스 변경은 없음** — CONTEXT의 "ZIP 외
  깨끗한 상태"는 소스 관점에서 참이며, state 파일 변경은 오케스트레이션 활동의
  정상 결과로 판단된다.
- 부수 경고: 두 state 파일에 대해 `LF will be replaced by CRLF` 경고 출력(저장소에
  줄바꿈 자동 변환 설정이 있음을 시사).

### 4. 충돌/덮어쓰기 후보별 병합 지침 (배치 잠정안 대비)

| 대상 | 현황 | 지침 |
|---|---|---|
| `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/DATA_MODEL.md`, `docs/DEVELOPMENT_PLAN.md` | 존재하지 않는 신규 경로 | 덮어쓰기 위험 없음. 신규 생성. 생성 후 `PROJECT_CONTEXT.md` §6와 README Repository map에서 참조 |
| `prompts/IMPLEMENTATION_WORKFLOW.md` | `prompts/` 디렉터리 자체가 없음 | 신규 디렉터리+파일. 위험 없음 |
| `AGENTS.md` (병합) | 존재, 37줄 프로토콜 규칙 | **보존**: Operating rules 8개, Worker boundaries 5개, Technology neutrality 전체(또는 스택 기록 후 최소 문구 조정). **통합**: RepoLens 고유 규칙을 신규 섹션으로 추가. 통째 교체 금지 — .orca 문서들이 이 파일을 참조 |
| `README.md` (병합) | 존재, 186줄 템플릿 README | **보존**: Orca 전제조건, Principles, Quick start, Operating model, Important boundaries, Version compatibility 등 템플릿 운영 문서. **통합**: 상단에 RepoLens 프로젝트 정체성/설명 섹션 추가. **교체(갱신)**: Repository map 트리에 신규 파일(docs/*.md 4종, prompts/, .env.example) 반영 |
| `.gitignore` (규칙 추가) | 존재, 16줄 | append-only. 기존 8개 런타임 규칙+4개 OS/에디터 규칙+`!.env.example` 보존. 스택 결정에 따른 신규 규칙은 새 그룹으로 추가 |
| `.env.example` (신규) | 없음 | 신규 생성. 기존 `!.env.example` 네게이션이 이미 추적 허용 — ignore 규칙 추가 불필요. 실제 `.env`는 기존 `.env` 규칙으로 무시됨 |
| `docs/PROJECT_CONTEXT.md` (배치 목록엔 없으나 Phase C에서 채워짐) | 존재, 전부 TODO(§5만 실제 내용) | 덮어쓰기 대신 **필드 단위 채우기**: §1~§4, §6을 ZIP 문서 사실로 작성, §7에 결정 기록, §5 보존, "Replace this starter content" 노트 제거 |
| `.orca/state/STATE.md`, `CURRENT_TASK.md` | 존재, 현재 수정 상태(Coordinator 소유) | 배치 워커의 **수정 금지 대상**. Coordinator만 갱신 |

### 5. 그대로 보존해야 하는 목록

- `.orca/` 전체 오케스트레이션 파일: `START_HERE.md`, `ORCHESTRATION.md`(324줄, 정규
  규칙 원본), `COORDINATOR.md`(81줄), `protocols/TASK_PROTOCOL.md`(52줄),
  `protocols/REPORT_PROTOCOL.md`(71줄), `workers/ARCHITECT.md`·`IMPLEMENTER.md`·
  `QA_REVIEWER.md`·`INTEGRATOR.md`, `state/reports/.gitkeep`
- `.orca/state/STATE.md`, `.orca/state/CURRENT_TASK.md` — Coordinator 소유 라이브
  상태(배치 워커 수정 금지, 단 Coordinator가 갱신하는 것은 별개)
- `scripts/bootstrap.ps1`, `scripts/bootstrap.sh` — 검증 대상 3파일 경로가 유지되는
  한 그대로 유효
- `.gitignore` 기존 규칙 전체, `AGENTS.md` 기존 규칙 전체, `README.md` 템플릿 섹션
- gitignored 머신 로컬 파일: `.orca/local/run.md`(Run 바인딩), `.orca/tmp/spec-*.md`
  (태스크 spec) — 저장소 배치 작업과 무관, 손대지 않음

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| `find . -path ./.git -prune -o -print \| sort` (트리 인벤토리) | PASS | find 출력의 파일 22개 전부 §1 트리에 기록(디렉터리 9개도 트리 표기에 포함) |
| `git status --short --branch` | PASS | §3 출력 그대로 기록 (main...origin/main, state 2파일 M, zip ??) |
| `git log --oneline -5` | PASS | §3 출력 그대로 기록 (커밋 3개, HEAD af53d96) |
| `git diff` state 2파일 (수정 사유 확인) | PASS | Coordinator Wave 1 갱신임이 diff 내용으로 확인됨 |
| 보고서 파일 목록 ↔ 트리 대조 | PASS | 보고서에 나열된 파일 전부 §1 find 출력에 존재; find 출력의 모든 파일이 보고서 표/트리에 반영됨 |
| 읽기 전용 준수 (본 워커 수정 범위) | PASS | 생성한 파일은 보고서 1개뿐; 저장소 기존 파일 무수정 |

## Acceptance criteria

- [x] 디렉터리 트리 기록 — §1 (find 출력 기반, .git 제외, .orca/docs/scripts 포함)
- [x] 최상위 파일·PROJECT_CONTEXT.md 목적·병합 요약 — §2 표 (README 섹션 구조, AGENTS 규칙 개요, .gitignore 규칙 목록, PROJECT_CONTEXT TODO 상태, scripts 용도 포함)
- [x] Git 상태 확인+명령 출력 기록 — §3 (status/log 원문, state 파일 수정 사유 diff 확인 포함)
- [x] 충돌 후보별 병합 지침 — §4 (README/AGENTS/.gitignore/docs/PROJECT_CONTEXT/.env.example별 보존·통합·교체 지침)
- [x] 보존 목록 기록 — §5 (.orca/ 파일 목록, scripts/, 기존 규칙)

## Risks and limitations

- Git 상태가 CONTEXT 서술("ZIP 외 깨끗")과 달라 보이나, 확인 결과 오케스트레이션
  런타임 갱신임이 자명(state 파일 내용·diff). 사용자 변경 유실 위험은 없음.
- 배치 워커가 state 파일 2개의 ` M` 상태를 사용자 변경으로 오인해 되돌리면
  Coordinator 상태가 손상될 수 있음 — §2/§4에 금지 사항으로 명시.
- ZIP 내부 문서는 병렬 조사 태스크(task_b6b09e9b810d)의 범위 — 본 보고서는 ZIP의
  존재·크기·미ignore 사실만 기록.
- 줄바꿈 LF/CRLF 경고: 배치 워커가 작성하는 파일의 줄바꿈이 저장소의 줄바꿈 자동
  변환 설정과 충돌할 가능성.

## Remaining work

- 없음 (본 조사 태스크 완료). 후속: Coordinator의 배치 계획 확정(Phase B), 배치
  워커 디스패치(Phase C), ZIP 파일 처리(커밋 vs 추출 후 삭제) 결정 — 모두 본
  태스크 OUT 범위.