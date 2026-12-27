# Project State

> Compact recovery snapshot of project-wide facts. Orca runtime records remain
> authoritative for live Run/Task/Dispatch status. Update after meaningful transitions.

- **Project:** RepoLens — Phase 1 구현 (GitHub Repository Discovery)
- **Objective:** Phase 1: PAT 인증, 저장소 목록 수집·페이지네이션, 공개/비공개 구분, 메타데이터 DB 저장·upsert, 오류·rate limit 처리, 조회 API, 저장소 선택 UI, 토큰 비노출
- **Current milestone:** M2 진행 중 — Phase 1 Wave 2 잔여 (P1-3 API 진행 중, Wave 1 + P1-4 settlement 완료)
- **Overall status:** IN_PROGRESS
- **Last updated:** 2026-12-27

> Machine-local runtime information — including the Orca Run ID bound to this machine —
> lives in `.orca/local/run.md` (gitignored), not here. Never commit Run/Task/Dispatch
> runtime IDs to shared state files.

## Active work
- Phase 1: P1-3 API·오케스트레이션 (`ctx_cda0f25ff30a`) 진행 중 — Wave 2 잔여 단일 태스크
- Settlement 완료: P1-1(8cb6aa1) / P1-2(f8f6527) / P1-4 — Wave 1+프론트 전부 커밋됨

## Blockers / decisions
- 하드 블로커 없음 — **사용자 대기(비차단)**: `.env`의 `GITHUB_TOKEN` 설정 시 "실제 계정의 저장소 목록 수집" 완료 조건 검증 (§7.2 결정 7)
- Coordinator 결정 기록: P1-1 위임 관례 수락 / `script.py.mako` 모던화 Phase 2 이연 / ValidationError→502 매핑(P1-3 스펙 반영) / **P1-4 Risk #2 수락** — jsdom·testing-library 미도입(신규 의존성 결정 사안), 인터랙션 테스트 공백은 Phase 1 기준상 허용(Phase 7 E2E 기준에서 보완), 실API 연동 스모크는 P1-QA 게이트 범위

## Next action
- P1-3 settle → P1-QA Phase Gate 디스패치 (완료 조건 5건 + 명령 계약 재실행 + 토큰 비노출 + 실 DB upgrade 확인 + 백엔드 실동작 API 스모크) → Phase 1 체크포인트

## Recent completed work
- 2026-12-27: P1-4 settlement — 저장소 목록 UI 12파일, 테스트 44건, lint/test/build exit 0 독립 재검증, package.json 불변 확인
- 2026-12-27: P1-1 settlement (8cb6aa1) — Repository 모델+migration+upsert, 독립 재검증 (35 passed/ruff clean/왕복 exit 0/실 DB baseline 무접촉)
- 2026-12-27: P1-2 settlement (f8f6527) — GitHubClient+토큰 비노출+httpx 승격, 테스트 21건, 독립 재검증 통과
- 2026-12-27: Phase 1 착수 — Run 생성(run_33e8b5e6191d), PROJECT_CONTEXT §1/§7/§7.2(3225112), Wave 1 디스패치
- 2026-12-21: Phase 0 완료·검증 — QA APPROVED + push(16커밋) + CI 첫 run green(20/20 step)