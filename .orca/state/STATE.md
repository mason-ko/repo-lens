# Project State

> Compact recovery snapshot of project-wide facts. Orca runtime records remain
> authoritative for live Run/Task/Dispatch status. Update after meaningful transitions.

- **Project:** RepoLens — Phase 0 구현 (M0 문서 적재 완료 후속)
- **Objective:** Phase 0: 스택 결정 기록, Node 26 LTS 업그레이드, backend/frontend 초기화, SQLite+Alembic, lint/test/CI, 완료 검수
- **Current milestone:** M1 진행 중 — Phase 0 (완료: 결정 기록, Node 26, backend, frontend, SQLite+Alembic, lint/test 계약 / 다음: CI → 문서 → 검수)
- **Overall status:** IN_PROGRESS
- **Last updated:** 2026-12-21

> Machine-local runtime information — including the Orca Run ID bound to this machine —
> lives in `.orca/local/run.md` (gitignored), not here. Never commit Run/Task/Dispatch
> runtime IDs to shared state files.

## Active work
- Phase 0-7 GitHub Actions CI 구성 (.github/workflows/) — 디스패치 준비 중 (P0-6 명령 계약 표 참조)

## Blockers / decisions
- 없음 — P0-6 결정 3건 Coordinator 확정(관례): ① httpx==0.29.0 유지, httpx2 이관은 Phase 1 HTTP 클라이언트 전략 시점 ② ruff 0.17.8 기본 규칙셋 유지(명시 select 없음) ③ alembic 템플릿 lint 정책은 Phase 1 이월(권고: 템플릿 갱신)

## Next action
- P0-7 settlement → P0-8 (README+개발 문서 — P0-6 명령 계약 표 인용) → P0-9 (검수 QA, Phase Gate) → Phase 0 체크포인트 push 확인 (CI 첫 실측 run은 push 후 관측 가능)

## Recent completed work
- 2026-12-21: P0-6 settlement — ruff/pytest/vitest 명령 계약 확립(6 명령 독립 재실행 전부 exit 0, pytest 9.2.0 통과 = 결정 #8 증거), httpx==0.29.0 dev 고정, alembic 생성물 lint 수정(revision 불변)
- 2026-12-21: P0-5 settlement — SQLite+Alembic 커밋(독립 왕복 재실행 통과), 관례 3건 수락(루트 경로 해석/backend alembic 위치/빈 baseline)
- 2026-12-21: P0-4 settlement — frontend 스캐폴딩 커밋(독립 build 재실행 통과), TS 7.1.2 템플릿 기본 기록(결정 #9) / P0-3 settlement — backend 스켈레톤 커밋(독립 smoke 재실행 통과)
- 2026-12-21: Phase 0 Wave 1 완료 — P0-A 결정 기록(PROJECT_CONTEXT §7.1), P0-B Node 26.15.1 LTS 업그레이드 / M0 완료(적재 96d318e + push)