# Current Task

- **Task ID (runtime hint, machine-local):** P6-1 (in progress)
- **Dispatch ID (runtime hint, machine-local):** ctx_d27e2260249f
- **Title:** Phase 6-1: Recommendation/UserDecision 도메인 모델 + 마이그레이션
- **Role:** implementer
- **Status:** IN_PROGRESS — 워커 디스패치 완료 (스펙 `.orca/tmp/spec-p6-1-domain.md`, run_261df89b990f)
- **Acceptance criteria:** recommendations/user_decisions 테이블 + 6종 카테고리 어휘 + confidence 상수; 단일 마이그레이션(023842aaa24a 이후) round trip 실증; env.py 등록; 신규 테스트; 커맨드 계약 4종 exit 0 (기준선 593+4 + 신규)
- **Relevant context:** DATA_MODEL :104-137, :171-173, :183. Wave: P6-1→P6-2(평가 프로필)→P6-3(추천 정책)→P6-4(저장/오케스트레이션)→P6-5(결정 서비스)→P6-6(명세서 MD)→P6-7(문서)→P6-8(QA). 이월: R2 rule-2는 P6-2 어휘 선행, rule-5는 P6-3/P6-4 신규 코드에 적용 판단
- **Report:** `.orca/state/reports/` — implementer 보고서 예정

The Coordinator updates this file when a task becomes active and clears it when the task
is complete. Runtime IDs here are convenience hints for the machine that ran the Run; they
are not portable. After a resume on another machine, re-derive authoritative state from
Orca (`run-list` / `run-use`, `task-list`, `dispatch-show`) instead of trusting these IDs.