# Project State

> Compact recovery snapshot of project-wide facts. Orca runtime records remain
> authoritative for live Run/Task/Dispatch status. Update after meaningful transitions.

- **Project:** RepoLens — Phase 2 완료, Phase 3 준비 (정적 분석 엔진)
- **Objective:** Phase 2: 선택 저장소 전용 Workspace clone/update, 경로 검증, Git CLI 인자 안전, 실패 보고·재시도
- **Current milestone:** M3 완료 — Phase 2 QA APPROVED, push+CI 관측 중 → Phase 3 착수
- **Overall status:** IN_PROGRESS
- **Last updated:** 2026-12-27

> Machine-local runtime information — including the Orca Run ID bound to this machine —
> lives in `.orca/local/run.md` (gitignored), not here. Never commit Run/Task/Dispatch
> runtime IDs to shared state files.

## Active work
- Phase 2 체크포인트: QA 보고서 커밋 완료, push + CI 관측 진행 → Phase 3 Run 생성·스펙 작성·Wave 1 디스패치
- QA 잔여(비차단): 실계정 clone/update 검증 = 사용자 대기(GITHUB_TOKEN), symlink 테스트는 CI ubuntu에서 실행 예정

## Blockers / decisions
- 하드 블로커 없음 — **사용자 대기(비차단)**: `.env` `GITHUB_TOKEN` 설정 시 (1) Phase 1 실계정 sync 1회 실측 (2) Phase 2 실계정 clone+update 멱등 실측 (3) "실제 보유 레포 생태계 확인"에 따른 Phase 3 언어 지원 범위 확정 가능
- QA 발견 6 수락: subprocess 실행은 runner.py:127 전용 실증 — 타 파일 6건 매칭은 비실행 언급(독스트링/주석/테스트명), 규칙 의도 충족
- 제품 오너 전달 대기 항목: §7.3 결정 1 DATA_MODEL gap(clone-job/error 엔티티 부재 — 오류 이력 영속화 시 신규 테이블 필요)
- 이월 유지: httpx2(Starlette 외부 제약), script.py.mako, 동시성 잠금, jsdom/testing-library 의존성, 기동 로그 port 필드 격차, stderr whitelist 오탐 가능(§9 한계 수록됨)

## Next action
- push + CI 관측(Phase 2 첫 run — symlink 테스트 CI에서 실실행 예정) → Phase 3 체크포인트 보고 → Phase 3 착수(정적 분석 엔진: 파일 트리·통계·언어 감지·매니페스트·의존성·문서·테스트·CI 탐지 + git 이력 + 한도/제외 패턴, 완료 조건: 실제 또는 Fixture 저장소 5개 분석 + 원본 대조 + UNKNOWN/ABSENT 구분)

## Recent completed work
- 2026-12-27: P2-5 QA settlement — 판정 APPROVED, 완료 조건 5건 + 계약 8건(193+1skip/76 기대값 일치) + smoke 10종 + 문서 10건 + 안전 4항목(시크릿 0·control 7/7), 비차단 관찰 8건 기록
- 2026-12-27: P2-4 settlement (8c27d68) — DEVELOPMENT.md §9(+149 순수 삽입) + README 항목 8 + 인용 행 3, 61행 대조표 + 독립 spot check 7건 일치, 오염 0건, 문서 불일치 발견(ARCHITECTURE §7→실제 §5)을 무수정으로 처리
- 2026-12-27: P2-3 settlement (3b8e927) — 클론 서비스+API 5파일, pytest 193 passed+1 skipped 독립 재실행, worker 결정 10건 수락(D2 AUTH_FAILED 우선 순서)
- 2026-12-27: P2-1 settlement (ebeebdd) + P2-2 settlement (9536870) — git 인프라 143+1skip / 클론 UI 76/76
- 2026-12-27: Phase 1 완료 — QA APPROVED(12b6f7b) + push + CI run 52082614708 green
- 2026-12-21: Phase 0 완료·검증 — QA APPROVED + push(16커밋) + CI 첫 run green(20/20 step)