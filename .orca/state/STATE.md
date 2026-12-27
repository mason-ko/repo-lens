# Project State

> Compact recovery snapshot of project-wide facts. Orca runtime records remain
> authoritative for live Run/Task/Dispatch status. Update after meaningful transitions.

- **Project:** RepoLens — Phase 1 구현 (GitHub Repository Discovery)
- **Objective:** Phase 1: PAT 인증, 저장소 목록 수집·페이지네이션, 공개/비공개 구분, 메타데이터 DB 저장·upsert, 오류·rate limit 처리, 조회 API, 저장소 선택 UI, 토큰 비노출
- **Current milestone:** M2 진행 중 — Phase 1 구현 4/4 settled (P1-1~P1-4), 문서(P1-5) 진행 중 → QA 게이트
- **Overall status:** IN_PROGRESS
- **Last updated:** 2026-12-27

> Machine-local runtime information — including the Orca Run ID bound to this machine —
> lives in `.orca/local/run.md` (gitignored), not here. Never commit Run/Task/Dispatch
> runtime IDs to shared state files.

## Active work
- Phase 1-5 문서 task 디스패치 중 (`spec-p1-docs.md` — DEVELOPMENT.md §8 + README 1줄) — settle 후 P1-QA Phase Gate 디스패치 (직렬: QA가 문서 포함 검증하므로 읽기/쓰기 경합 방지)

## Blockers / decisions
- 하드 블로커 없음 — **사용자 대기(비차단)**: `.env`의 `GITHUB_TOKEN` 설정 시 "실제 계정의 저장소 목록 수집" 완료 조건 검증 (§7.2 결정 7)
- Coordinator 결정 (P1-3 settlement): CORS `allow_methods` 와일드카드 수락(dev origins 고정 경계·credentials 없음) / 정렬 관례 수락 / 매핑 외 upstream 4xx→일반 500 알려진 제한으로 수락(프론트 HTTP_status 폴백 — 실계정 운영서 관측 시 재평가) / 동시 sync 무잠금 MVP 수락(Phase 2 백그라운드 작업과 함께 재평가) / `run_sync` settings 파라미터 유보 수락
- 이전 결정 유지: P1-1 위임 관례 수락 / script.py.mako Phase 2 이연 / P1-4 테스트 전략 수락(jsdom 미도입, Phase 7 E2E에서 보완)

## Next action
- P1-5 settlement → P1-QA Phase Gate (완료 조건 5건 — 실계정 항목은 사용자 대기 기록 / 명령 계약 8건 재실행 / 토큰 비노출 / 문서 대조) → Phase 1 체크포인트 보고

## Recent completed work
- 2026-12-27: P1-3 settlement — repositories API(계약 shape·오류 매핑 4경로·CORS·DI) + run_sync 오케스트레이션, 실 DB upgrade(28f5a548b0c3), smoke·프리플라이트 독립 재검증, 52 passed
- 2026-12-27: P1-4 settlement (4905fd6) — 저장소 목록 UI 12파일, 테스트 44건, lint/test/build exit 0 독립 재검증
- 2026-12-27: P1-1 settlement (8cb6aa1) / P1-2 settlement (f8f6527) — 도메인·migration·upsert / GitHub 커넥터·토큰 비노출
- 2026-12-27: Phase 1 착수 — Run 생성(run_33e8b5e6191d), PROJECT_CONTEXT §1/§7/§7.2(3225112)
- 2026-12-21: Phase 0 완료·검증 — QA APPROVED + push(16커밋) + CI 첫 run green(20/20 step)