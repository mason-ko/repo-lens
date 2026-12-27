# Project State

> Compact recovery snapshot of project-wide facts. Orca runtime records remain
> authoritative for live Run/Task/Dispatch status. Update after meaningful transitions.

- **Project:** RepoLens — Phase 1 구현 (GitHub Repository Discovery)
- **Objective:** Phase 1: PAT 인증, 저장소 목록 수집·페이지네이션, 공개/비공개 구분, 메타데이터 DB 저장·upsert, 오류·rate limit 처리, 조회 API, 저장소 선택 UI, 토큰 비노출
- **Current milestone:** M2 진행 중 — Phase 1 Wave 2 (P1-3 API 디스패치, P1-4 프론트 진행 중)
- **Overall status:** IN_PROGRESS
- **Last updated:** 2026-12-27

> Machine-local runtime information — including the Orca Run ID bound to this machine —
> lives in `.orca/local/run.md` (gitignored), not here. Never commit Run/Task/Dispatch
> runtime IDs to shared state files.

## Active work
- Phase 1 Wave 2: P1-3 API·오케스트레이션 (`spec-p1-api.md` — Coordinator 추가 결정 2건 반영: 실 DB `alembic upgrade head` 전제, ValidationError→502 매핑) 디스패치 중
- P1-4 저장소 목록 UI 병행 진행 중 (frontend/src 소유)

## Blockers / decisions
- 하드 블로커 없음 — **사용자 대기(비차단)**: `.env`의 `GITHUB_TOKEN` 설정 시 "실제 계정의 저장소 목록 수집" 완료 조건 검증 (§7.2 결정 7)
- Coordinator 결정 기록 (P1-1/P1-2 settlement): upsert 부가 관례(커밋별 트랜잭션·미지 키 무시·부분 갱신·ValueError fast-fail) 수락 / `external_id` String(64)·문자열 길이 표 관례 고정 수락 / `script.py.mako` 모던화는 Phase 2 진입 조건으로 이연 기록 / P1-2 Risk #6(`infrastructure/__init__.py` docstring)는 cosmetic — 무조치
- P1-2 "저장소 전체 ruff 실패" 관측은 병행 작업 중 과도기 상태 — P1-1 auto-fix 후 현재 트리 전체 통과 확인 (settlement 시점 재실행 증거)

## Next action
- P1-3 settle → P1-4 settle → P1-QA Phase Gate (완료 조건 5건 + 명령 계약 재실행 + 토큰 비노출 점검 + 실 DB upgrade 확인) → Phase 1 체크포인트

## Recent completed work
- 2026-12-27: P1-1 settlement (커밋 8cb6aa1) — Repository 모델 17필드 + migration 28f5a548b0c3 + upsert 3갈래, 독립 재검증 (pytest 35 / ruffclean / 왕복 exit 0 / 실 DB baseline 무접촉)
- 2026-12-27: P1-2 settlement (커밋 f8f6527) — GitHubClient 페이지네이션·typed 오류 3종·토큰 비노출, httpx 승격, 테스트 21건, 독립 재검증 통과
- 2026-12-27: Phase 1 착수 — Run 생성(run_33e8b5e6191d), PROJECT_CONTEXT §1/§7/§7.2 갱신(3225112), Wave 1 디스패치
- 2026-12-21: Phase 0 완료·검증 — QA APPROVED + push(16커밋) + CI 첫 run green(20/20 step)