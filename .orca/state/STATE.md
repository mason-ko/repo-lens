# Project State

> Compact recovery snapshot of project-wide facts. Orca runtime records remain
> authoritative for live Run/Task/Dispatch status. Update after meaningful transitions.

- **Project:** RepoLens — Phase 1 구현 (GitHub Repository Discovery)
- **Objective:** Phase 1: PAT 인증, 저장소 목록 수집·페이지네이션, 공개/비공개 구분, 메타데이터 DB 저장·upsert, 오류·rate limit 처리, 조회 API, 저장소 선택 UI, 토큰 비노출
- **Current milestone:** M2 진행 중 — Phase 1 Wave 1 (도메인/커넥터/프론트 병렬)
- **Overall status:** IN_PROGRESS
- **Last updated:** 2026-12-27

> Machine-local runtime information — including the Orca Run ID bound to this machine —
> lives in `.orca/local/run.md` (gitignored), not here. Never commit Run/Task/Dispatch
> runtime IDs to shared state files.

## Active work
- Phase 1 Wave 1 (병렬 ×3): P1-1 도메인 모델·migration·upsert / P1-2 GitHub 커넥터 / P1-4 저장소 목록 UI — 스펙 `.orca/tmp/spec-p1-{domain,github,frontend}.md`
- Wave 2 대기: P1-3 API·오케스트레이션 (`spec-p1-api.md` — Wave 1 settle 후 디스패치, P1-1/P1-2 산출물 선행 필요)

## Blockers / decisions
- 하드 블로커 없음 — **사용자 대기(비차단)**: `.env`의 `GITHUB_TOKEN` 설정 시 "실제 계정의 저장소 목록 수집" 완료 조건 검증 실행 가능 (§7.2 결정 7 — 현재 fixture/MockTransport 전략으로 구현 검증)
- 결정 기록 완료: PROJECT_CONTEXT §7 테이블 4행(Phase 0 종료, N1/O-A~O-E 이연, httpx 유지, alembic lint 관례) + §7.2 Phase 1 통합 결정 8건 (사용자 위임 2026-12-27)

## Next action
- Wave 1 settlement (검증→커밋) ×3 → Wave 2 P1-3 디스패치 → P1-QA Phase Gate (완료 조건 5건 + 명령 계약 재실행 + 토큰 비노출 점검)

## Recent completed work
- 2026-12-27: Phase 1 착수 — Run 생성, PROJECT_CONTEXT §1/§7/§7.2 갱신, 스펙 4건 작성, Wave 1 디스패치 준비
- 2026-12-21: Phase 0 완료·검증 — QA APPROVED(완료 조건 5/5, 계약 8/8, 안전 4/4) + push(16커밋) + CI 첫 run green(20/20 step)
- 2026-12-21: P0-3~P0-9 settlement (backend/frontend 스켈레톤, SQLite+Alembic, 명령 계약, CI, 문서화, 검수 QA) / Wave 1 (결정 기록 + Node 26.15.1 LTS) / M0 완료(적재 96d318e + push)