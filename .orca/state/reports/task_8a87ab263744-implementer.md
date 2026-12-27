# Phase 8-7 문서 wave — DEVELOPMENT.md §15 + NC-A/C/D 문서 패스 (wave 7/8) - Implementer Report

- Task ID: task_8a87ab263744
- Dispatch ID: ctx_7cb9e8b6523d
- Report outcome: SUCCEEDED
- Date: 2026-12-28

## Summary

Phase 8 (Repository Comparison) 전 표면을 DEVELOPMENT.md §15로 문서화했다 — H2 `## 15. Repository Comparison (Phase 8)` (:1732) + H3 골격 15.1–15.10 (:1748–2008), 인용 출처 표 앞 pure insertion 블록 305행, 그리고 P7-10 QA가 라우팅한 NC-A/NC-D 문서 패스를 수행했다. 모든 인용은 현재 HEAD에서 재실측했다 (identity 6쌍 byte 대조 스크립트, openapi/alembic/wc/git log 실측 — 보고 복사 금지 준수). 명령 계약 7항 exit 0 + 베이스라인 정확 (pytest 897 passed + 4 skipped / npm test 314 passed - 36 files) + pip 1항 skip (선례 계승 — pyproject.toml 무변경). NC-C는 "앵커 검증 결과 정상, 무편집 + NC 큐 신규 항목"으로 해소했다. commit/push는 수행하지 않았다 (Coordinator 영역 — P8-6 선례).

## Files

- `docs/DEVELOPMENT.md`: 1769 → 2078행 (wc -l convention), numstat +321/-12. §15 pure insertion 블록 = :1732-2036 (305행 — insertion hunk 삭제 0). NC 교정 편집 8곳 (§11.3/§12 ×4/§13/§14.1/§14.7 표 행). 인용 출처 표 (:2037-) 무수정 (P7-9 deletion-0 선례 계승). 순수 LF (CR 바이트 0 확인).
- 본 보고서: `.orca/state/reports/task_8a87ab263744-implementer.md` (신규).

무접촉 증명: `git status` = `M docs/DEVELOPMENT.md` + 본 보고서 (untracked)뿐 — 코드/frontend/backend/migration/타 문서 일체 diff 0. `backend/pyproject.toml` 포함 `git diff HEAD` 0 실측 (pip skip 근거).

## §15 구조와 앵커 (P8-8 handoff 좌표)

| 위치 | 내용 |
|---|---|
| :1732 | H2 `## 15. Repository Comparison (Phase 8)` |
| :1748 | 15.1 도메인 모델과 마이그레이션 (P8-1) |
| :1770 | 15.2 결정적 비교 정책 (P8-2) |
| :1786 | 15.3 LLM 의미 유사성 계층 (P8-3) |
| :1817 | 15.4 오케스트레이션과 영속화 (P8-4) |
| :1851 | 15.5 API — 트리거와 relations 라우트 (P8-5) |
| :1884 | 15.6 UI — Flow C 화면 (P8-6) |
| :1936 | 15.7 완료 조건 매핑과 오너 등급 결정 계승 |
| :1955 | 15.8 검증 명령과 베이스라인 (P8-7 실측) |
| :1971 | 15.9 인용 대조표 (27행) |
| :2008 | 15.10 한계·보류 (9항목) |
| :2037 | `## 인용 출처` (무수정) |

완료 조건 4항목 매핑 위치: §15.7 (:1936) — `docs/DEVELOPMENT_PLAN.md` :218-221 완료 조건 1:1 ↔ 구현면 대응표.

## Worker 결정 큐 (R-87.7 기록 항목)

1. **H2 제목** = "## 15. Repository Comparison (Phase 8)" — §14 패턴 미러 (영문 이름 + Phase N).
2. **H3 골격** = 제공된 후보 골격 (15.1–15.10) 그대로 채택.
3. **§15.9 인용 대조표** = 27행 독립 표. §14.7 관행 문구 ("아래 행은 전부 P7-9 작성 시점 현재 작업 트리에 재실측했다..." — 현재 :1657) 계승. 인용 출처 표에는 행 추가 없음 — P0–P6 소스 목록이며 P7-9 deletion-0 선례상 기록된 결정 없는 추가 금지.
4. **NC-A :991 "호출자가 아직 없다" 절 보존** — 역사적 범위 서술 ("이 Phase" 한정 + P5-5 보고서 Risks + 직후 절이 Phase 7 역할 위임)이고 앵커 행이 아님. 앵커·한정부만 교정, 절 자체는 원문 유지.
5. **NC-D 방법** = 직접 byte 대조 (JSDoc " * " prefix strip 후): evaluation 쌍 원시 행역 46행 (양쪽 fence 포함) 전수 byte 통과, 44행은 fence 제외 본문 행수 (:20-63/:9-52). 나머지 4쌍 (analysis 43 / decision 47 / reevaluation 34 / settings 8) 무변화 IDENTICAL. 수치는 원래 정확 (44 = 본문 행수) — 관행 표기 명확화 편집.
6. **NC-C = 검증·무편집** — 문서 내 4개 앵커 (evidence.ts :4-6/:8-51/:181/:194 — 현재 :1385/:1671 행 위치) 전부 HEAD에서 정상 검증 (evidence.ts는 bab0e53 이후 무변경). QA가 지적한 느슨함은 코드 내부 인용 (evidence.ts porting note가 "docstring :9-50"이라 인용하나 실제 `app/api/schemas/evidence.py` docstring 행역은 :1-66, fence :7-46) — 코드 수정은 무접촉 범위 → NC 큐 신규 항목 (라우팅: 향후 코드 접촉 wave, NC-B 방식).
7. **한계 배치** = §15.10 (9항목) — §14.8 배치 패턴 미러.
8. **comparison.ts identity 자가 검증** — `backend/app/api/routes/comparison.py:39-101` ↔ `frontend/src/api/comparison.ts:7-69` = 63/63 IDENTICAL (mismatch 0) — mechanical identity 6쌍째를 §15.6에 기록.
9. **frontend comparison 54건 자가 카운트** — clients 3 (:214 describe) + helpers 16 + view 24 + hook 6 + App 2 (:97/:125) + integration 3 (comparison 2 + navigation 1) = 54 — P8-6 R-86.7 기록과 일치.
10. **pip install -e ".[dev]" skip** — P7-9 선례 계승: pyproject.toml 무변경 (`git diff HEAD` 0 실측 증명).
11. **행수 관행 = wc -l** — 사후 wc 감사에서 off-by-one 2건 적발·수정 (migration `89행`→88행, integration test `188행`→187행). 신규 파일의 git stat (+N)과 wc (N-1) 차이 패턴 (마지막 줄 unterminated) 기록.
12. **프로세스 기록 (정직 보고)**: §15 최초 삽입 시도 (단일 대형 Edit)는 초안 생성 손상 (잔여 fragment, 비라틴 문자 혼입)으로 도구가 거부됨 (old_string 불일치 — 파일 무수정, 부작용 0). 저장소 밖 파트 파일 4개 + 행번호 splice (head/tail) 전략으로 복구, 파트별 read-back + 오염 스캔 + 경계 덤프 검증. 6-range 스캔은 ASCII/Devanagari 손상을 잡지 못함 → 생성 콘텐츠 시각 read-back 필수라는 교훈 기록.

## NC 큐 상태

### 교정함 (이번 wave)

**NC-A** — `main.py` 패밀리 7곳 (현재 좌표 기준):

| 현재 좌표 | 절 | 변경 요약 |
|---|---|---|
| :672 | §11.3 | `main.py:25`/`:78` → `main.py:25-34`/`:95` (import 블록 / evidence include_router 행) |
| :779-781 | §12 도입부 | "작성 시점 관측" 한정부 추가 + 현재 HEAD (라우터 9개 등록 — `:25-34`/`:93-104`) |
| :931 | §12.2 | 기동 로그 앵커 `main.py:44-50` → `main.py:61-68` |
| :992-994 | §12.4 | :779과 동일 패턴 (한정부 + HEAD 앵커). "호출자가 아직 없다" 절은 보존 (결정 4) |
| :997 | §12.4 | 기동 로그 앵커 → `main.py:61-68` |
| :1041-1044 | §13 도입부 | 한정부 + HEAD 앵커 추가 |
| :1703 | §14.7 표 행 | `:25-33/:41/:92-99` → `:25-34/:42/:93-104`; "include_router 8줄/openapi 18" → "라우터 import 블록(8 모듈)/include_router 9줄 — openapi 경로 19/operations 20 실측(GET 13 + POST 7 — /comparisons 이중 메서드) (P8-7 NC-A 재실측)" |

**NC-D** — §14.1 (:1392-1395 현재 좌표): "44행 IDENTICAL" → 관행 명확화: "8-53` IDENTICAL — 원시 행역 46행(양쪽 fence 포함) 전수 byte 통과이고, 44행은 fence 제외 본문 행수(:20-63/:9-52)이다(P8-7 재실측). 나머지 4쌍 무변화 IDENTICAL)" (결정 5).

### 유지 / 신규 항목 (이번 wave 무수정 — 라우팅)

- **NC-B 유지**: `schemas/evaluation.py:141-142` 제5출처 — 향후 backend 접촉 wave 라우팅 불변 (이번 wave backend 0 접촉).
- **NC-C 신규 항목**: evidence.ts:4-6 porting note 내부 인용 느슨함 ("docstring :9-50" vs 실측 docstring :1-66/fence :7-46) — 코드 수정 = 향후 코드 접촉 wave (NC-B 방식 라우팅). 문서 앵커 4개는 정상 (결정 6).
- **신규 drift 4영역 7좌표 (기록만, 무수정)** — P8-7 범위 = NC-A/C/D 전용 (task 지시). 현재 좌표:
  - (a) :1386-1387 §14.1 "fetch 합계 17종(GET 11 + POST 6)" → 실측 19종(GET 12 + POST 7 — 모듈별 `request<` grep); "openapi 경로 18" → 경로 19/operations 20; "/health만 미피복"은 여전히 참.
  - (b) :1412-1414 §14.2 App.tsx 앵커: nav 3링크 :25-27 → 4링크 :29-34 (비교 :33); AppShell :56 → :42-57; 화면 라우트 7종 :57-63 → 8종 :63-70 (/comparisons :70); catch-all :64-72 → :71-79.
  - (c) :1673 §14.7 표 행 — App.tsx 동일 항목.
  - (d) :1467-1470 §14.3 fixtures "12종(:14-192)" → 14종/240행 (P8-6 +2: makeComparisonRelation :214 / makeComparisonSkip :235).
  - (e) :1697 표 행 — fixtures 동일 항목.
  - (f) :1532-1539 §14.4 integration "4파일 **7 테스트**" → 5파일 10 테스트 실측 (navigation 1→2 :64 신규; comparison.integration 2건 신규 :118/:168).
  - (g) :1698 표 행 — integration 동일 항목.
  - 라우팅: 다음 문서 wave 또는 오너 판단.

## 오너 등급 결정 계승 (이번 wave 신규 결정 없음 — 정직 계승)

§15.7에 2그룹으로 기록: (1) 파생 임계값 70 + shared-dep 보조 근거 (3조건), (2) Fraction half-up 반올림, (3) per-side cap 50 (`MAX_EVIDENCE_ITEMS` — `evaluation/limits.py:21`), (4) `deferred_judgement` 신규 skip 코드, (5) prompt_version 갭 (PromptVersion 테이블 미사용 — 오너 큐), (6) run resolution {SUCCEEDED, PARTIALLY_SUCCEEDED} + 단일 커밋 원자성, (7) ValueError→502 매핑, (8) nav 라벨 한국어 ruling + pair 선택 UI + evidence deep-link 부재 (정직 노트) + POSSIBLE_DUPLICATE "중복 가능성" 어휘. — 전 항목 P8-1~P8-6 보고서/docstring에서 wave별 기록으로 계승한 것이며 이번 wave에서 새 오너 결정을 만들지 않았다.

## P8-8 Handoff

- §15 앵커 좌표: 위 구조 표 (H2 :1732, H3 10곳, 블록 :1732-2036).
- 베이스라인 실측값 (P8-7): pytest 897 passed + 4 skipped (42.68s) / comparison 서브셋 6파일 166 passed (6.26s) / ruff check 클린 / ruff format 158 files / npm test 314 passed - 36 files / build 182 modules - 359.93 kB - 160ms / alembic 단일 head `4cb172bedbba` / openapi 경로 19 - operations 20 (GET 13 + POST 7) / wave 커밋 `3835f41` `9c23884` `4fa1d61` `3a29daf` `8fc1be9` `b2465a8` / P8-6 stat 14 files +2073/-23.
- 완료 조건 매핑 위치: §15.7 (:1936).
- NC 상태: A 교정 / B 유지 / C 검증+신규 항목 / D 교정 / drift 4영역 기록만 — 좌표 일체 위 NC 큐 섹션.
- 작업 트리는 미커밋 상태 — commit/settlement는 Coordinator 영역 (P8-6 선례).

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| `ruff check .` (backend) | PASS | "All checks passed!" — exit 0 |
| `ruff format --check .` | PASS | "158 files already formatted" — exit 0 |
| `pytest` (전체) | PASS | **897 passed + 4 skipped** (42.68s) — exit 0, 스펙 베이스라인 정확 일치 |
| `pytest` comparison 서브셋 (6파일) | PASS | **166 passed** (6.26s) — §15.8/15.9 인용 근거 |
| `npm ci` / `npm run lint` | PASS | exit 0 / exit 0 |
| `npm test` | PASS | **314 passed - 36 files** — 스펙 베이스라인 정확 일치 |
| `npm run build` | PASS | exit 0 — 182 modules, 359.93 kB, 160ms |
| `pip install -e ".[dev]"` | SKIP | P7-9 선례 — pyproject.toml 무변경 (`git diff HEAD` 0 실측) |
| `alembic heads` | PASS | 단일 head `4cb172bedbba` |
| openapi in-process 실측 | PASS | 경로 19 / operations 20 (GET 13 + POST 7) — /comparisons 이중 메서드 |
| byte 대조 스크립트 (identity 6쌍) | PASS | evaluation 46 raw/44 body + analysis 43 + decision 47 + reevaluation 34 + settings 8 + **comparison 63/63 — 전쌍 IDENTICAL (mismatch 0)** |
| wc -l 감사 (행수 주장 파일 전수) | PASS | off-by-one 2건 적발·수정 (migration 88 / integration 187) — 나머지 정확 |
| 오염 스캔 | PASS | 아래 오염 스캔 섹션 — 6-range 0 hit + positive control 6/6 + 비-Hangul 덤프 §15 신규 심볼 0 |
| 디스크 검증 (메모리 교훈 적용) | PASS | wc 2078 / grep 마커 (`작성 시점 관측` ×4, `main.py:61-68` ×2, `원시 행역 46행` ×1, `operations 20 실측` ×1, `(88행)` ×1, `(187행` ×1) / 구 문자열 grep 0 (`main.py:44-50`, `:25-33/:41/:92-99`, `44행 IDENTICAL` 구문, `(89행)`, `(188행`) |
| git 경계 | PASS | `git status` = DEVELOPMENT.md 단일 M + 보고서; numstat +321/-12; commit/push 미수행 |
| 안전 규칙 | PASS | 시크릿 0 노출, 저장소 스크립트 실행 0 (테스트 실행 = §4 명령 계약 범위), 외부 LLM 전송 0, GitHub write 0, 파괴 명령 0 |

## Acceptance criteria

- [x] R-87.1 §15 pure insertion — H2+H3 10곳, 삽입 블록 :1732-2036 (305행) 삭제 0; §1–§14 본문은 NC 교정만; 인용 출처 표 무수정; numstat +321/-12 (§15 hunk 순수 +, NC hunk은 R-87.4 승인 교정)
- [x] R-87.2 커버리지 — 6 wave (P8-1~P8-6, 커밋 실측) 전수 file:line 앵커; 완료 조건 4항목 매핑 (§15.7 — DP :218-221); 오너 등급 결정 정직 계승 (2그룹); 한계 정직 기록 (§15.10 — 9항목)
- [x] R-87.3 인용 규율 — 전 인용 현재 HEAD 재실측 (byte 대조 + grep + wc + openapi/alembic 실측); 전 수치 자가 실측 (테스트 수 = 자가 재실행, 커밋 = git log, 앵커 = grep/wc); 보고 복사 금지 준수 (§14.7 관행 문구만 계승)
- [x] R-87.4 NC 교정 — NC-A 7곳 교정 (구→신 표), NC-C 검증 무편집 + 신규 큐 항목, NC-D 관행 명확화; 기타 drift 4영역은 NC 큐 기록만 (무수정); NC-B 상태 기록
- [x] R-87.5 명령 계약 — 7항 exit 0 정확 일치 (897+4 / 314·36 / 158 files) + pip 1항 skip (선례 + git 증명)
- [x] R-87.6 오염 스캔 — 대상 = DEVELOPMENT.md + 본 보고서; 6-range 0 hit + positive control 6/6 (chr() 픽스처 — 사용 후 삭제 + 부재 확인) + 비-Hangul 덤프 (§15 신규 심볼 0); PYTHONIOENCODING=utf-8; U+ 참조는 코드포인트 텍스트만
- [x] R-87.7 보고서 — worker 결정 큐 12항목, 오너 등급 계승, NC 상태, 신규 drift, P8-8 handoff (§15 앵커 + 베이스라인 + 매핑 위치), 변경 파일/명령/결과/리스크/잔여 업무 — 본 문서

## Risks and limitations

- 행번호 drift 한계: §15 앵커는 작성 시점 실측 기록 (§14.7 관행 계승) — 이후 wave에서 drift 발생 시 NC 큐 라우팅 (신규 drift 4영역이 이미 큐에 기록됨).
- 신규 drift 4영역 미수정: P8-7 범위 = NC-A/C/D 전용 (task 지시) — §14.1/§14.2/§14.3/§14.4 + 표 행 3곳은 HEAD 대비 stale, 보고서에 좌표 기록.
- NC-B 유지: backend 접촉 필요 — `schemas/evaluation.py:141-142`.
- 프로세스 리스크: 생성 손상 1회 발생 (결정 12) — part-file + read-back 전략으로 차단했으나, 대형 편집 시 재발 가능.
- 미커밋 상태: 작업 트리가 변경을 보유 — settlement는 Coordinator 영역.

## Remaining work

- P8-8 wave (범위는 Coordinator 지정; 문서 wave 근거 = §15 앵커 + 본 보고서 NC 상태).
- NC 큐: NC-B (backend 접촉 wave) + NC-C 신규 항목 (코드 접촉 wave) + drift 4영역 (다음 문서 wave 또는 오너 판단).
- 오너 큐 계승: prompt_version 갭 (PromptVersion 테이블), 3+ 저장소 선택, LLM 비활성 전용 모드, ValueError 코드 확정 등 (P8-5/P8-6 기록 유지).

## Worker decision log

| Decision | Rationale |
|---|---|
| H2 = "## 15. Repository Comparison (Phase 8)" | §14 패턴 미러 (영문 이름 + Phase N) |
| H3 골격 = 후보 15.1–15.10 그대로 | task 제공 골격이 wave 구조와 일치 |
| 인용 대조표 = §15.9 독립 표 (27행) | 인용 출처 표는 P0–P6 소스 목록 — P7-9 deletion-0 선례, 기록된 결정 없는 행 추가 금지 |
| NC-A :991 "호출자가 아직 없다" 절 보존 | 역사적 범위 서술 ("이 Phase" 한정 + P5-5 Risks + 직후 절이 Phase 7 위임), 앵커 행 아님 |
| NC-D = 관행 명확화, 수치 수정 아님 | 44 = 본문 행수가 원래 일치 (QA W-Q6), 원시 46 자가 실측 통과 |
| NC-C = 무편집 + 신규 큐 항목 | 문서 앵커 4개 정상; 느슨함은 코드 내부 인용 — 코드 수정은 무접촉 범위 |
| 삽입 전략 = 파트 파일 + splice | 단일 대형 Edit이 손상으로 거부됨 — 검증된 파트 + read-back + 경계 덤프 (부작용 0 복구) |
| 행수 관행 = wc -l | P8-6 보고서 및 §14 선례와 일치 — 감사로 off-by-one 2건 적발·수정 |
| 한계 = §15.10 9항목 | §14.8 배치 미러; UI 관측 가능 행위 (envelope 소실/stale 라벨) 원문 인용 포함 |
| 미커밋 | commit/settlement는 Coordinator 영역 (P8-6 선례) |

## 오염 스캔

- 스캐너: `.orca/tmp/scan_argv.py` (저장소 제공 — task 승인), `PYTHONIOENCODING=utf-8` (cp949 크래시 교훈).
- Range (코드포인트 참조만): CJK U+4E00-U+9FFF, kana U+3040-U+30FF, Cyrillic U+0400-U+04FF, ZWSP U+200B, Thai U+0E00-U+0E7F, Latin Extended U+1E00-U+1EFF. Hangul 음절 블록 (U+AC00-U+D7A3 등)은 합법 문서 어휘 — 제외 (스캐너 설계).
- 대상: `docs/DEVELOPMENT.md` (편집 전 baseline 0 hit → 편집 후 0 hit → 행수 교정 2건 후 재스캔 0 hit) + 본 보고서 (기재 후 1차 스캔에서 5 hit 적발 — 초안 혼입 CJK 코드포인트 U+63AA ×1/U+51FA ×1/U+5904 ×1/U+76F2 ×1/U+533A ×1, :44/:73/:163 — 한글 등가 표기로 교정, 재스캔 0 hit 확인).
- Positive control: 6 range chr() 픽스처 (U+4E00/U+3042/U+0401/U+200B/U+0E01/U+1E01 — 리터럴 없이 코드포인트 생성) → 6/6 검출 확인. 픽스처는 저장소 밖 스크래치 디렉터리에서 생성, 사용 후 삭제 + 부재 확인 (0 잔존).
- 비-Hangul 덤프 (6-range 사각지대 보완): 원본 (git HEAD)과 §15 블록의 비-ASCII·비-Hangul 코드포인트 전수 대조 — **§15 신규 심볼 0**: §15가 사용한 9종 (§ · × – — … → ↔ ≠ — U+00A7/U+00B7/U+00D7/U+2013/U+2014/U+2026/U+2192/U+2194/U+2260) 전부 원본 문서 확립 집합 (19종)에 포함 (집합 차이 = 공집합 스크립트 재확인).
- 자가 검열 노트: 6-range 스캐너는 ASCII/라틴 계열 손상을 잡지 못함 — 생성 콘텐츠는 시각 read-back으로 보완 (결정 12 프로세스 기록 참조).