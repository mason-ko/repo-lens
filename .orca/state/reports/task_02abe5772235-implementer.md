# Phase 9-3 공개 준비 스펙 — LICENSE 제안 + CONTRIBUTING + 이슈 템플릿 + 릴리스 체크리스트 + Docker 평가 (wave 3/4) — Implementer Report

- Task ID: task_02abe5772235
- Dispatch ID: ctx_31a086a06d5b
- Report outcome: SUCCEEDED
- Date: 2026-12-28

## Summary

Phase 9 세 번째 wave — 공개 준비 표면(DEVELOPMENT_PLAN :231-235 작업 5건 + :242 완료 조건)을
문서화했다. 신규 5 파일: `LICENSE`(루트 — MIT 제안 + copyright placeholder) + `CONTRIBUTING.md`
(루트 — 한국어 단일 출처 인용) + `.github/ISSUE_TEMPLATE/`(bug·feature markdown 최소 집합) +
`docs/RELEASE_CHECKLIST.md`(점검 절차 문서). **코드 무접촉 wave** — Docker 미작성(:231 조건
미충족 — 평가 근거는 본 보고서 기록만), README 크로스링크 미수행(GitHub 자동 detection 표면 —
R-93.1 권장 비수행), 템플릿 산출물은 inventory 표만(수정·삭제 0). 커맨드 계약 전항 독립 실측 —
베이스라인 exact 일치(897+4 / 314·36 / 158 files / 182 modules). commit/push 미수행(Coordinator
영역 — P9-1/P9-2 선례).

작업 중 HEAD 변화 관측: `51cf14b`(시작) → `1713933`(Coordinator P9-2 settlement —
`.orca/state/` 3파일: CURRENT_TASK.md / STATE.md / task_575ef592b346 보고서). 인용 표면 무영향
(P9-2 drift 관측 패턴과 동일 — settlement는 `.orca/state/` 한정).

## Files

- `LICENSE`: **신규 wc 20행** (wc -l convention — 미종료행), 순수 ASCII(비-ASCII 0), MIT 원문
  영문 verbatim + `Copyright (c) 2026 [Owner name]` placeholder(실명 미확정 — 오너 큐).
- `CONTRIBUTING.md`: **신규 wc 75행**, 한국어, 단일 출처 인용 관행(재게재 금지). 작업 중
  인용 귀속 교정 1건(read-back 단계 — 아래 오염 스캔 섹션).
- `.github/ISSUE_TEMPLATE/bug_report.md`: **신규 wc 33행** (markdown — frontmatter name/about만).
- `.github/ISSUE_TEMPLATE/feature_request.md`: **신규 wc 27행** (동일 형식).
- `docs/RELEASE_CHECKLIST.md`: **신규 wc 57행**, 한국어, 점검 절차 문서(point-in-time 한정어).
- 본 보고서: `.orca/state/reports/task_02abe5772235-implementer.md` (신규).

무접촉 증명: `git status` = 신규 4 경로(`LICENSE` / `CONTRIBUTING.md` /
`.github/ISSUE_TEMPLATE/` / `docs/RELEASE_CHECKLIST.md`) + 본 보고서뿐. `git diff HEAD --stat`
= **0행**(README/docs 8종/backend/frontend/.env.example/.gitignore/.github/workflows/ci.yml/
scripts/prompts/AGENTS.md/.orca 추적 표면 전부 무변경). Dockerfile·compose 미생성(ls 관측).

## 제안 근거 일체 (Worker decision queue — Ruling 1/2/3)

1. **LICENSE = 루트 + MIT 원문 + placeholder** (Ruling 1 수락):
   - 위치 = 루트 `LICENSE`(GitHub 자동 검출 — R-93.1). 텍스트 = MIT 원문 영문 verbatim
     (canonical 21행 형태 — GitHub license 관행). copyright holder =
     `Copyright (c) 2026 [Owner name]` placeholder — **실명 채움 금지**(오너 큐 항목 6).
   - placeholder 표기 형태 = `[Owner name]` 대괄호 ASCII(spec 예시 형태) — LICENSE 영문
     verbatim 관행 유지를 위해 한국어 표기는 쓰지 않았다.
2. **LICENSE 트레이드오프 기록** (MIT vs Apache-2.0):
   - MIT: 템플릿 생태계 관행(README "GitHub Template setup" 경로 — 템플릿 재사용자 기대),
     최대 단순성(허가 조항 단일), 라이선스 텍스트 부담 최소.
   - Apache-2.0: 특허 명시 허여 + 특허 보복 조항 + NOTICE 관행 — 엔터프라이즈·법무 검토에
     유리하나 텍스트 복잡도와 재사용자 진입 장벽이 높다.
   - 근거 = AGENTS.md operating rules 7: "No convention exists, propose the smallest
     reasonable choice and record it." → 최소 합리 선택 = MIT.
   - **결정 권한 = 오너** — 본 wave는 제안이지 최종 선택이 아니다(오너 큐 상속 항목 3).
3. **CONTRIBUTING 위치 = 루트 `CONTRIBUTING.md`**:
   - GitHub community standards 자동 detection 관행(루트 자동 검출이 지배 관행 — 라이선스와
     동일 표면 논리). 대안 docs/(명명 관행 일관)은 거절: CONTRIBUTING은 설계 문서가 아니라
     커뮤니티 표면이다.
   - 언어 = **한국어**: 프로젝트 문서 한국어 관행 일관(ONBOARDING/DATA_PRIVACY/DEVELOPMENT.md
     전부 한국어) + 단일 출처 인용 대상이 전부 한국어 문서(재게재 금지 관행상 포인터 문서의
     언어도 한국어가 자연). 국제화 트레이드오프: README Orca 절은 영문(템플릿 산출물)이나
     제품 표면은 한국어 — 기록.
4. **이슈 템플릿 형식 = markdown + 최소 집합(bug + feature)**:
   - **GitHub UI 미관측 — 정직 한계**(R-93.4). form(`config.yml`) vs markdown 트레이드오프:
     form은 구조화 입력을 제공하지만 YAML 스키마(labels/validations 등)의 GitHub UI 검증이
     불가능한 표면 — 미관측. markdown은 스키마 의존 위험이 없다.
   - frontmatter = `name`/`about`만 — labels/title/assignees 거절(라벨 존재 여부를 GitHub UI
     없이 검증 불가 — 미존재 라벨 참조는 이슈 생성 실패 위험).
   - 내용 = 프로젝트 표면 미러(발명 요구사항 0): 시크릿 경고(DATA_PRIVACY §4 + AGENTS.md
     안전 규칙) / 기대 환경(ONBOARDING §2.1) / MVP 범위 제외(README "초기 개발 범위" 6종
     mirror).
   - 보안 신고 전용 템플릿 거절: MVP에 보안 인증 표면이 없고(README 제외 항목), 시크릿 규율
     경고는 두 템플릿에 내장되어 있다.
5. **릴리스 체크리스트 위치 = `docs/RELEASE_CHECKLIST.md`**:
   - docs/ 명명 관행 일관(대문자 — DATA_PRIVACY/ONBOARDING 선례) + 스펙 권장(R-93.6 "docs/
     권장"). 루트 거절 근거: GitHub 자동 detection 표면이 아니다(CONTRIBUTING/LICENSE와 다른
     표면). 언어 = 한국어(프로젝트 문서 관행).
   - 체크리스트 성격 = **점검 절차 문서** — 실행 결과 발명 금지(P9-3 point-in-time 관측값 +
     "최신 파동 보고서 기준" 한정어 — ONBOARDING §5.1 관행 계승).
6. **README 크로스링크 = 미수행**:
   - R-93.1 "권장 아님" + GitHub 자동 detection(루트 LICENSE/CONTRIBUTING은 커뮤니티 표면
     자동 표시) — README 접촉의 정당한 근거 부재. 대안으로 CONTRIBUTING 내 내부
     상호링크(RELEASE_CHECKLIST 참조)로 응집도를 owned 파일 안에서 확보했다.
7. **Docker = 미작성** (Ruling 4): Docker 평가 섹션 참조 — :231 조건 절 미충족의 정직 처리.
8. **"docs/ 7종" 정합**: 스펙 R-93.3은 "docs/ 7종 — ONBOARDING·DATA_PRIVACY 포함"이라 했다.
   관측 = docs/ 파일 8개. 정합: 제품 문서 7종(PRD/ARCHITECTURE/DATA_MODEL/DEVELOPMENT_PLAN/
   DEVELOPMENT/ONBOARDING/DATA_PRIVACY) + `PROJECT_CONTEXT.md`(템플릿 구동 경계 — README Orca
   절 "Edit docs/PROJECT_CONTEXT.md" 지시 표면). CONTRIBUTING 표는 관측 8파일 그대로
   (PROJECT_CONTEXT 행에 "§7 — 영문" 경계 노트).
9. **wc convention**: 신규 파일 전부 미종료행(final byte `.` = 0x2E) — DATA_PRIVACY.md(`)`)/
   ONBOARDING.md(`)`) 동일 관행 계승. wc -l = 20/75/33/27/57.

## Docker 필요성 평가 (R-93.5 / Ruling 4 — 기록만, 미작성)

평가 재료(P9-2 handoff 계승 4건) + 평가:

- (a) **Dockerfile/compose 부재** — 루트 관측(Dockerfile·compose 파일 없음).
- (b) **컨테이너화 비용 신호** — 볼륨 마운트 필요 표면: DB 파일(저장소 루트
  `repository_intelligence.db`) + `workspace/`(클론) + `.env`(시크릿) — local-first 표면
  (DATA_PRIVACY §2). 마운트 토폴로지 복잡도 = 이식 이득 대비 비용.
- (c) **명령 계약은 cwd 기반 플랫폼 무관** (DEVELOPMENT.md §1: "명령 계약은 cwd 기준이라
  플랫폼 무관") — 기존 검증 표면이 이미 플랫폼 무관하여 Docker의 한계 효용이 낮다.
- (d) **Docker 실행 수요 신호 미관측** — STATE.md 오너 대기(GITHUB_TOKEN 실계정·LLM
  엔드포인트 등)에 Docker 수요 기록 0건.

**결론 = 필요성 미확인** — :231 원문 조건("Docker 실행은 필요성이 확인된 경우 추가")의 조건절이
충족되지 않았다 → Dockerfile·compose·문서 절 모두 미작성(정직 처리). 재평가 트리거 = Docker
수요 신호 관측(오너 요청·배포 표면 확인 시).

## 템플릿 산출물 inventory (R-93.7 / Ruling 5 — 보고서만, 수정·삭제 0)

| 경로 | 정체성(1행) | 공개 범위 판단 |
|---|---|---|
| `AGENTS.md` | 저장소 전역 에이전트 규칙 — Orca 오케스트레이션 계층 + RepoLens 제품 계층 병합(2 rule layers) | 오너 큐 |
| `.orca/START_HERE.md` | Coordinator 진입점(템플릿) | 오너 큐 |
| `.orca/ORCHESTRATION.md` | 오케스트레이션 canonical rules(템플릿) | 오너 큐 |
| `.orca/COORDINATOR.md` | Coordinator 역할 파일(템플릿) | 오너 큐 |
| `.orca/protocols/` | TASK_PROTOCOL.md · REPORT_PROTOCOL.md(템플릿) | 오너 큐 |
| `.orca/workers/` | ARCHITECT · IMPLEMENTER · QA_REVIEWER · INTEGRATOR 역할 4종(템플릿) | 오너 큐 |
| `.orca/state/` | STATE.md · CURRENT_TASK.md · reports/ — 오케스트레이션 상태 + 파동 보고서(tracked; `.orca/local/`는 gitignore 경계) | 오너 큐 |
| `prompts/IMPLEMENTATION_WORKFLOW.md` | 로컬 에이전트 구현 작업 템플릿(한국어 — 제품 적응 표면) | 오너 큐 |
| `scripts/bootstrap.ps1` · `bootstrap.sh` | 템플릿 검증 스크립트(Orca prerequisite 확인 — v1.0.1; 제품 설치 스크립트 아님 — ONBOARDING §2.4) | 오너 큐 |
| `README.md` Orca 절(:109-318) | "Orca Development Template — v1.0.1" H2부터 EOF — 제품 영역(:1-106)과 :107 `---` 구분선 기준 | 오너 큐 |
| `.github/workflows/ci.yml` | **프로젝트 CI** — 내용 정체성 = P0-6/P0-7 명령 계약 8종 매핑(파일 헤더 주석 "Phase 0-7: basic CI"); 템플릿 표준 위치(.github/workflows/) 경계 관찰 | 오너 큐 |
| `docs/PROJECT_CONTEXT.md` | 경계 관찰 — docs/ 위치이나 템플릿 구동(README Orca 절 "Edit ... before" 지시) + 제품 내용(영문 — §7 결정 로그 7.1-7.9) | 오너 큐 |

경계 관찰 요약: ci.yml = 프로젝트 저작 내용 + 템플릿 표준 위치. PROJECT_CONTEXT.md =
템플릿 구동 파일 + 실질 제품 내용(영문). 공개 범위 판단 전수 = 오너 큐(본 wave 수정·삭제 0).

## 완료 조건 매핑 표 (R-93.8 — P9-1 §6 / P9-2 표 선례)

| 항목(DEVELOPMENT_PLAN Phase 9) | 판정 | 앵커 | wave 내 위치 |
|---|---|---|---|
| :232 라이선스 선택 | **제안 완결** — LICENSE 파일(MIT 제안 + placeholder); 최종 선택 = 오너 큐 | 루트 LICENSE | P9-3 |
| :233 CONTRIBUTING | **충족** — CONTRIBUTING.md(루트, 한국어, 단일 출처 인용) | 루트 CONTRIBUTING.md | P9-3 |
| :234 이슈 템플릿 | **충족** — .github/ISSUE_TEMPLATE/(bug + feature markdown 최소 집합) | .github/ISSUE_TEMPLATE/ | P9-3 |
| :235 릴리스 체크리스트 | **충족** — docs/RELEASE_CHECKLIST.md(절차 문서 — point-in-time 한정어) | docs/RELEASE_CHECKLIST.md | P9-3 |
| :242 공개 가능한 README 및 라이선스 준비 | **충족(제안 단계)** — README 온보딩 영역 = P9-1 완결; 라이선스 = 본 wave 제안 파일(오너 최종 선택 대기) | README 문서·온보딩 영역 + LICENSE | P9-1 + P9-3 |
| :231 Docker 실행 | **평가 기록만** — 필요성 미확인(위 4 재료); 미작성 = 조건절 정직 처리 | 본 보고서 Docker 절 | P9-3 |
| :238-240 (새 사용자 실행 / LLM 분석 / 보호 원칙 문서화) | **본 wave 무영향** — ONBOARDING·DATA_PRIVACY·README diff 0(git diff HEAD 0행 증명); 표면 유지 | ONBOARDING / DATA_PRIVACY(유지) | P9-1/P9-2 표면 |
| :241 핵심 기능 테스트 통과 | **충족(기존 표면)** — 커맨드 계약 exact: pytest 897+4 / frontend 314·36(독립 실측) | DEVELOPMENT.md §검증 명령 계약 | 기존 + P9-3 실측 |
| :230 테스트 및 샘플 Fixture | **기존 표면 충족** — 테스트 스위트 + Fixture 2 표면(ONBOARDING §5); Fixture 전용 자산 = 오너 큐(P9-1 결정 4 상속) | ONBOARDING §5 | 기존 + 오너 큐 |

## 커맨드 계약 실측 (R-93.9 — baseline exact binding, Ruling 6)

| # | 명령 (cwd) | P9-3 실측 | 베이스라인 | 판정 |
|---|---|---|---|---|
| 1 | `pip install -e ".[dev]"` (backend/) | SKIP — pyproject.toml 무접촉 proof(`git diff HEAD` 0행) | 선례 계승 (P9-1/P9-2) | ✓ |
| 2 | `ruff check .` (backend/) | "All checks passed!" exit 0 | 클린 | ✓ |
| 3 | `ruff format --check .` (backend/) | "158 files already formatted" | 158 files | **exact** |
| 4 | `pytest` (backend/) | **897 passed, 4 skipped** (31.75s) exit 0 | 897+4 | **exact** |
| 5 | `npm ci` (frontend/) | exit 0 — 110 packages, "found 0 vulnerabilities" | exit 0 | ✓ |
| 6 | `npm run lint` (frontend/) | exit 0 (oxlint) | exit 0 | ✓ |
| 7 | `npm test` (frontend/) | **314 passed · 36 files** (Test Files 36 passed (36) / Tests 314 passed (314)) | 314·36 | **exact** |
| 8 | `npm run build` (frontend/) | exit 0 — **182 modules transformed**, 359.93 kB (113ms) | 182 modules | **exact** |

전항 편차 0 — 문서 wave 코드 무접촉 증명과 정합(Ruling 6 blocking 조건 미발동). pytest 호명 =
`.venv/Scripts/python.exe -m pytest`(DEVELOPMENT.md §4 문서화된 로컬 등가 형태). build 크기
359.93 kB = P9-2 기록과 일치.

## 오염 스캔 결과 (R-93.10)

- 스캐너: `.orca/tmp/scan_argv.py`(저장소 제공 — `.gitignore`의 `.orca/tmp/` 패턴 대상),
  `PYTHONIOENCODING=utf-8`. Range(코드포인트 참조만): CJK U+4E00-U+9FFF, kana U+3040-U+30FF,
  Cyrillic U+0400-U+04FF, ZWSP U+200B, Thai U+0E00-U+0E7F, Latin Extended U+1E00-U+1EFF.
  Hangul 음절 블록은 제외(스캐너 설계).
- 대상: 신규 5 파일 + 본 보고서. 신규 5 파일 각 **0 hit / TOTAL 0**(CONTRIBUTING은 인용
  귀속 교정 후 재스캔 0). **본 보고서: 작성 후 스캔에서 5 hit(CJK 3곳) 적발·교정** —
  U+62D3+U+6251 → `토폴로지` / U+5934 → `헤더` / U+6E32+U+67D3 → `렌더링`; 어휘 1건은
  별도 자기 적발(`관동류` → `관측과 동류` — 스캐너 blind-spot) → 전수 교체 후
  재스캔 0. P9-2 생성 손상 10건 계승 재확인: 스캐너는 CJK를 잡으나 어휘 계열은 blind-spot.
- Positive control: 6 range chr() 픽스처(리터럴 없이 코드포인트 생성 — ASCII U+0041 + Hangul
  U+AC00 음성 대조 포함) → **6/6 검출**(range당 hit 1), 음성 대조 0 hit. 픽스처 + 덤프 스크립트는
  저장소 밖 스크래치(chat-scratch)에서 생성, 사용 후 삭제 + 부재 확인("No such file or
  directory").
- 비-Hangul 덤프(blind-spot 확장): `LICENSE` 비-ASCII **0종**(순수 ASCII — MIT 영문 verbatim
  기대 정합). 한국어 4 파일 각 **3종** = 확립 4종 집합(ONBOARDING 선례 U+00A7/U+00B7/
  U+2014/U+2192)의 부분집합 — 차집합 공집합(→ U+2192는 본 wave 미사용): CONTRIBUTING
  § ×11 / · ×32 / — ×18; bug_report § ×2 / · ×6 / — ×3; feature_request § ×1 / · ×7 / — ×3;
  RELEASE_CHECKLIST § ×11 / · ×13 / — ×15. 전 종류 선례 확인(DATA_PRIVACY 확립 집합 기존).
- **시각 read-back(ASCII/어휘 blind-spot 관행 — P8-7 결정 12 / P9-2 생성 손상 10건 계승)**:
  한국어 4 파일 전문 read-back — **인용 귀속 교정 1건**: CONTRIBUTING의 "AGENTS.md operating
  rules — Source of Truth 관행" 라벨이 부정확(AGENTS.md "Source of Truth"는 RepoLens Agent
  Development Rules 하위 절이지 operating rules 번호 목록이 아님 — P9-2 settlement가 교정한
  §4.3 보충 출처 혼동 관측과 동류) → 원문 인용으로 교체: AGENTS.md "Source of Truth" 원문
  "If documents conflict, stop and report the conflict."(:76 verbatim — 절 :68). 교정 후
  재검증: 마커 grep(신규 1 / 구문 0) + 스캐너 0 hit + 덤프 3종 불변 + wc 75 불변.
- 순수 LF: 신규 5 파일 CR 바이트 0. 미종료행(final byte 0x2E) = 관행(위 proposal 9).
- U+ 인용: 본 보고서와 문서 전부 code-point 텍스트만(리터럴 오염 문자 0).
- 본 보고서 심볼 인벤토리(정직 기록 — 종류 수준): 확립 4종(§ U+00A7 / · U+00B7 / — U+2014 /
  → U+2192 — →는 교정 기록·HEAD drift 인용에 사용) + ×(U+00D7 — 개수 표기, DEVELOPMENT.md
  확립 집합 기존) + ✓(U+2713 — 커맨드 계약 판정 열, P9-1/P9-2 보고서 선례) = 합계 6종.
  전 종류 스캐너 6-range outside — 선례 확인(→는 ONBOARDING 확립 집합 포함).

## 오너 큐 (본 wave 기록만)

상속(P9-1/P9-2):

1. **실 로컬 LLM 엔드포인트 연동 검증** (:239 — 오너 대기).
2. **템플릿 산출물 공개 범위 inventory 판단** (위 표 12행 — ci.yml·PROJECT_CONTEXT 경계 포함).
3. **라이선스 최종 선택** (MIT 제안 수락 vs Apache-2.0 vs 기타 — 트레이드오프 위 기록).
4. **GITHUB_TOKEN 실계정 검증** (상속 — sync/clone 실데이터).
5. **샘플 Fixture 전용 자산 필요성** (P9-1 결정 4 상속).

신규(P9-3):

6. **LICENSE copyright holder 실명 채움** — placeholder `[Owner name]` → 실명(R-93.2/Ruling 1;
   공개 전 완료 필요 — Risks 참조).
7. **이슈 템플릿 형식 확정** — markdown 제안 → GitHub UI 관측 후 form 전환 여부 판단
   (R-93.4 정직 한계; frontmatter name/about는 양 형식 공존 표면).

## P9-4 handoff (QA 게이트 감사 표면)

- **완료 조건 5건 판정 자료**: 위 매핑 표(:232/:233/:234/:235/:242 + :231 평가 + :238-241
  교차 무영향) — 각 항목 판정 등급 + 앵커 + wave 위치.
- **문서 인용 감사 표면**: CONTRIBUTING 인용 목록(ONBOARDING §2/§2.4/§5.1/§5.2,
  DEVELOPMENT.md §검증 명령 계약/§6 CI 매핑 요약, DATA_PRIVACY §4/§4.3, ARCHITECTURE §10,
  AGENTS.md Git 규칙·Source of Truth·안전 verbatim, README 설계 원칙 3·초기 개발 범위,
  ci.yml 관측) + RELEASE_CHECKLIST 인용 목록(DEVELOPMENT.md §검증 명령 계약/§요구 환경,
  ONBOARDING §5.1/§2.1/§6, PROJECT_CONTEXT §7.9, ci.yml, `4a496ec` 선례) + 이슈 템플릿
  인용(DATA_PRIVACY §4, ONBOARDING §2.1, README 초기 개발 범위, AGENTS.md 안전). 전부 절명
  인용(문서 내 코드 행번호 0 — P9-2 결정 9 관행).
- **오염 스캔 대상 목록**: 신규 5 파일 + 본 보고서(스캐너 6-range + 덤프 확립 집합 부분집합 +
  positive control 6/6 + read-back).
- **NC 큐 상태**: P9-2 계승 무변경 — NC-B(schemas/evaluation.py:141-142 제5 occurrences —
  차기 backend 접촉 wave) / NC-C(evidence.ts 느슨 행번도) / NC-1(prompts.py 인용 stale
  :26→:38·:57→:70) / drift 4영역 7좌표 기록만 + P9-2 settlement 관측 1건(§4.3 보충 출처
  혼동 — NC 후보). 본 wave 신규 NC 0건 — read-back 교정 1건은 wave 내 수정 완료(NC 라우팅
  불요).
- **베이스라인**: 897+4 / 314·36 / 158 files / 182 modules / build 359.93 kB (P9-3 실측 —
  커맨드 계약 표).
- **HEAD**: wave 시작 `51cf14b` → 현재 `1713933`(settlement drift — `.orca/state/` 3파일
  한정, 인용 표면 diff 0).

## Verification

| Command/check | Result | Evidence |
|---|---|---|
| `ruff check .` / `ruff format --check .` (backend/) | PASS | exit 0 / exit 0 — "All checks passed!" / "158 files already formatted" (baseline exact) |
| `pytest` (backend/) | PASS | **897 passed, 4 skipped** (31.75s) — baseline exact |
| `pip install -e ".[dev]"` | SKIP | 선례 — pyproject.toml 무접촉(`git diff HEAD` 0행 실측) |
| `npm ci` / `npm run lint` | PASS | exit 0 (110 packages / "found 0 vulnerabilities") / exit 0 (oxlint) |
| `npm test` | PASS | **314 passed · 36 files** — baseline exact |
| `npm run build` | PASS | exit 0 — **182 modules transformed**, 359.93 kB (113ms) — baseline exact |
| git 경계 | PASS | status = 신규 4 경로 + 보고서만; `git diff HEAD --stat` 0행; README 크로스링크 미수행; Dockerfile·compose 미생성 |
| HEAD drift 검증 | PASS | `51cf14b..1713933` = `.orca/state/` 3파일만(보고서 +302행 / CURRENT_TASK 16변경 / STATE 10변경 — 합계 316 insertions / 12 deletions) — 인용 표면 무영향 |
| 오염 스캔 | PASS | 신규 5 파일 0 hit(교정 후 재스캔 포함) + 보고서 5 hit 적발·교정 → 재스캔 0 + positive control 6/6 + 음성 0 + 덤프: wave 파일 확립 3종 부분집합 / 보고서 6종(인벤토리) + LICENSE ASCII 0 + 픽스처·스크립트 삭제 부재 확인 |
| 디스크 검증 (메모리 교훈 적용) | PASS | 마커 grep(신규 1 / 구문 0 / 파일별 특징 문자열 각 1) + wc 20/75/33/27/57 + CR 0 ×5 + final byte 0x2E 관행 |
| 안전 규칙 | PASS | 시크릿 0 노출(.env 내용 미읽기), 저장소 스크립트 실행 0(테스트 실행 = 명령 계약 범위), 외부 LLM 전송 0, GitHub write 0, commit/push 0, 파괴 명령 0 |

## Acceptance criteria

- [x] R-93.1 스코프·owned paths — 신규 5 파일 + 보고서 한정; 무접촉 증명(diff HEAD 0행);
  README 크로스링크 미수행(근거 기록); Docker 미작성; 템플릿 산출물 inventory만(수정·삭제 0)
- [x] R-93.2 LICENSE — MIT 제안 + placeholder(실명 미채움); 트레이드오프 기록; 결정 권한 =
  오너 명시
- [x] R-93.3 CONTRIBUTING — 단일 출처 인용(재게재 0); 기여자 흐름 정직 기록(미관측 — 플랫폼
  표준 권고안으로 명시); 언어 = 한국어 제안+근거
- [x] R-93.4 이슈 템플릿 — .github/ISSUE_TEMPLATE/ markdown 최소 집합(bug+feature); GitHub UI
  미관측 정직 한계 명시; 내용 = 프로젝트 표면 미러(발명 0)
- [x] R-93.5 Docker — 필요성 미확인 결론; 미작성; 평가 근거 4 재료 보고서 기록만
- [x] R-93.6 릴리스 체크리스트 — docs/RELEASE_CHECKLIST.md; 절차 문서(실행 결과 발명 0);
  point-in-time 한정어
- [x] R-93.7 inventory — 보고서 표 12행; 수정·삭제 0; 공개 범위 = 오너 큐
- [x] R-93.8 매핑 표 — :231-235/:242 + :238-241 교차 무영향
- [x] R-93.9 커맨드 계약 — 8항 독립 실측, baseline exact(897+4 / 314·36 / 158 / 182 —
  blocking 미발동)
- [x] R-93.10 오염 스캔 — 0 hit + positive control 6/6 + 덤프 + read-back(교정 1건) +
  U+ code-point-only
- [x] R-93.11 보고서 — 필수 섹션 전수(변경 목록·제안 근거·트레이드오프·Docker·inventory·
  매핑·실측·스캔·decision 큐·오너 큐·P9-4 handoff·risks·remaining)

## Risks and limitations

- **GitHub UI 미관측**: 이슈 템플릿 렌더링·frontmatter 동작은 플랫폼 지식 기반이며 실 렌더링
  미관측 — markdown 보수 선택으로 위험 최소화; form 전환 = 오너 큐 항목 7.
- **LICENSE placeholder 상태**: 실명 채움 전 공개 = 미완성 상태(오너 큐 항목 6 — 공개 전
  완료 필요). RELEASE_CHECKLIST §5에 점검 항목으로 등재했다.
- **베이스라인 수치 point-in-time**: P9-3 실측값 — 최신 파동 보고서가 기준(문서 내 한정어
  명시 — RELEASE_CHECKLIST §1).
- **작업 중 HEAD 이동**: `51cf14b → 1713933`(settlement) — 인용 표면 diff 0 검증(P9-2 동
  패턴); settlement commit은 Coordinator 영역.
- **기여 흐름 관행 미관측**: CONTRIBUTING 권고안 절 = GitHub 플랫폼 표준 도출(관측 관행
  아님 — P9-1 "도출 절차(관측 아님)" 선례 명시). 브랜치 보호 등 저장소 설정은 관측 표면 밖.
- **경계 판단 관측 기록**: ci.yml(프로젝트 내용 + 템플릿 위치)·PROJECT_CONTEXT(템플릿 구동 +
  제품 내용) — 공개 범위 판단은 오너.
- 프로세스: read-back에서 인용 귀속 교정 1건 적발·교정(스캐너 range 밖 — 영문 라벨/어휘
  blind-spot 재확인; P9-2 생성 손상 10건 계승). 스캐너 단독 검증 불충분 — 다층 검증 유지.

## Remaining work

- P9-4 QA 게이트(read-only — 본 보고서 + 매핑 표 + 인용 감사 표면이 감사 자료).
- Phase 9 체크포인트(§7.10 기록 + §1 갱신 + push + CI 관측 + 오너 보고서 — RELEASE_CHECKLIST
  §3 패턴).
- 오너 큐 7건(위) — Coordinator 이관.
- NC 큐: 본 wave 신규 0건 — P8-7/P9-1/P9-2 계승 항목 무변경.

## Worker decision log

| Decision | Rationale |
|---|---|
| LICENSE = 루트 + MIT 원문 + `[Owner name]` placeholder | Ruling 1 + GitHub 자동 검출 + 영문 verbatim 관행 |
| CONTRIBUTING = 루트 + 한국어 | GitHub community standards 자동 detection + 프로젝트 문서 한국어 관행 + 인용 대상 한국어 |
| 이슈 템플릿 = markdown + frontmatter name/about만 + bug·feature 최소 집합 | GitHub UI 미관측 — 스키마/라벨 의존 위험 거절; 시크릿 규율 내장 |
| 보안 전용 템플릿 거절 | MVP 보안 인증 표면 없음 — DATA_PRIVACY §4 경고 양 템플릿 내장 |
| RELEASE_CHECKLIST = docs/ 대문자 명명 | 스펙 권장 + 명명 관행 일관 + 자동 detection 표면 아님 |
| README 크로스링크 미수행 | R-93.1 권장 비수행 + 자동 detection 표면 존재 — 정당한 근거 부재 |
| Docker 미작성 | Ruling 4 — :231 조건절 미충족; 4 재료 평가 = 필요성 미확인 |
| docs 표 = 관측 8파일 그대로 | 스펙 "7종" 정합 기록(제품 7 + PROJECT_CONTEXT 경계) — 관측 우선 |
| wc convention(미종료행) | DATA_PRIVACY/ONBOARDING 동일 관행 계승 |
| 인용 귀속 교정(Source of Truth 원문) | P9-2 §4.3 출처 혼동 관측과 동류 예방 — 원문 인용 교체 + 재검증 |
| commit/push 미수행 | Coordinator 영역(P9-1/P9-2 선례) |