# PRD — 통합 브랜치 PR base 정합화 + 추천 점수 0.1점 단위

**유형:** 하네스 메타 변경

> 간소 PRD. 사용자 결정: Q1 = 1(head = 앵커 시 `(← parent)` base, 미표기 시 develop→main→master). r2: [4]·[5] r1 지적 반영. r4: 평가 순서·원격 검사 대상·삭제 브랜치 판정 통합·ancestor 검사 제거·재진입 기록 단순화. r3: trunk 앵커 stale 생략·parent 원격 부재 판정·수동 오버라이드 관계·재진입/Lite 기록·조건 기반 로컬 git 예외·기각 대안 추가.

## 변경 이유

| # | 문제 | 영향 |
|---|------|------|
| 1 | 병렬 개발 도입(PR #95·#96) 후 흐름은 `임시 워크트리 태스크 브랜치 → 통합 브랜치(로컬 직렬 머지) → base(PR)`. 그러나 `rp-ship` PR base 자동 감지는 `통합 브랜치:` 앵커를 **PR 타깃(base)** 으로만 해석(구 방식: 태스크 → 통합 PR). 통합 브랜치 자신이 head 인 최종 PR 에서 감지 결과가 `--base <head 자신>` 이 되는 미정의 케이스 발생 | 최종 PR 생성 실패·오판·위반 보고. 예시(museum-finder `--base feat/mvp-v1`)도 구 방식 기준 |
| 2 | 절대 규칙 "커밋·PR·머지는 `rp-ship` 경유 필수"의 예외가 `rp-ship` 내부 절차뿐. `rp-dev` 로컬 git 조작(초기 이관 커밋·태스크 커밋·`--no-ff` 머지·`docs/tasks.md` 갱신 커밋·`merge origin/[base]`/`merge <통합브랜치>` 반영·`reset --merge`)이 예외 목록에 없음 | 정상 절차가 리뷰에서 위반으로 판정될 여지 |
| 3 | stale 판정 parent 기본값(`main`)과 base 감지 체인(develop→main→master)이 상이 | 동일 문서 내 기본값 이중 정의 |
| 4 | 질문 추천 점수가 0.5점 단위라 선택지 간 변별력 부족 (사용자 요청: 0.1점 단위, 기준 유지) | 근소 차 표현 불가 |

## 결정

| 항목 | 결정 |
|------|------|
| 용어 | **trunk** = repo default branch ∪ {develop, main, master}. **기본 체인** = `origin/develop → origin/main → origin/master` 원격 존재 첫 브랜치 |
| head 판정 | `rp-ship` 실행 워크트리의 `git branch --show-current`. 감지 소스(`docs/tasks.md`·`CLAUDE.md`)는 해당 워크트리 루트 기준 |
| 전역 선검사 | head ∈ trunk → fail-closed (자동 감지·메타 분기 전 경로, 수동 `--base` 면제) |
| 평가 순서 (head = 앵커) | (전역 선검사 통과 후) ① parent 파싱 → ② **parent == 앵커이면 즉시 fail-closed** → ③ parent 검증 → ④ 최종 base 원격 존재 확인. 앵커(head) 자체의 원격 존재·stale 검사는 생략(PR 결정이 push 보다 선행) |
| head = 앵커 분기 | 소스 1·2 앵커 1건 채택 후 head = 앵커이면 최종 통합 PR → base = 앵커 parent(미표기 시 기본 체인) |
| parent 검증 (head = 앵커) | parent ∈ trunk → 채택. parent ∉ trunk(중첩 통합) 원격 존재 → **stale** = trunk 원소 t 중 하나에 대해 `origin/t..origin/<parent>` 0커밋 AND `origin/<parent>..origin/t` ≥1커밋(기존 rp-ship stale 조건) → 기본 체인 fallback + 1줄 통지. 양방향 0커밋(t 와 동일 tip)은 삭제 브랜치 판정의 merged PR 기준으로 확정, 미충족 시 parent 채택. 그 외 parent 채택(stacked PR). parent 원격 부재 → 아래 "삭제 브랜치 판정" |
| 삭제 브랜치 판정 | 원격 부재 브랜치(parent 또는 head ≠ 앵커 분기의 비-trunk 앵커)는 `gh pr list --head <브랜치> --state all --json state,mergedAt,headRefOid` 의 **최신 PR 1건이 MERGED 이고 그 headRefOid 가 trunk 에 포함**되면 stale → 기본 체인 fallback + 1줄 통지, 그 외(미머지·0건) fail-closed. 수용 위험: 최신 머지 후 동일 이름 브랜치에 추가 커밋 후 삭제된 경우 — PR diff 가 [9]·CI 를 그대로 거치므로 수용 |
| head ≠ 앵커 | 기존 규칙(앵커 = base) 유지. **앵커 ∈ trunk 이면 stale 검사 생략**(develop 이 main 포함 시 오탐 차단). 앵커 ∉ trunk 이면 기존 stale 검사(포함 대상 = trunk 전체), 원격 부재면 "삭제 브랜치 판정" |
| parent 파싱 | 앵커 라인 내 `\(←\s*`?([A-Za-z0-9/_\-]+)`?\s*\)` 1건. 라인에 `(←`·`(<-` 토큰이 있는데 정규식 불일치·2건+·공백 포함 시 fail-closed(ASCII `(<-` 미지원 명시). 토큰 없으면 미표기 |
| parent 기본값 단일화 | 미표기 parent = 기본 체인 (기존 stale 판정의 `main` 고정 대체). trunk 앵커는 stale 검사 생략이므로 회귀 없음 |
| 원격 존재 검사 대상 | 기존 "감지된 브랜치 원격 부재" fail-closed 는 **최종 base** 에만 적용 |
| Fail-closed 추가 | (1) 최종 base = head (전 경로, 수동 오버라이드 포함) (2) head ∈ trunk (자동 감지·메타 분기 경로 — 메인 클론 실행 시 역방향 PR 차단). 수동 `--base <X>` 는 (2) 면제(develop → main 릴리스 PR 경로 보존) |
| parent 기록 주체·시점 | 기록 대상 = 소스 1(`docs/tasks.md`) 앵커 한정. `rp-task`([6])는 `통합 브랜치:` 만 기록. `rp-dev`([7]) 4단계 **신규 생성 시에만** 사용한 `origin/[base]` 를 `(← <base>)` 로 기록 → 5단계 초기 커밋. 재진입(6단계): parent 표기 있으면 그 값을 `[base]` 로 채택(`merge origin/[base]` 포함, parent stale·원격 부재 시 위 판정 동일 적용 → fallback 결과로 갱신·커밋), 미표기면 유저 지정 base > 기본 체인 순 채택, 유저 지정 시 `(← <base>)` 기록·커밋(기본 체인이면 기록 없이 케이스 2). Lite 트랙·`tasks.md` 부재·소스 2 앵커는 기록 생략 |
| 로컬 git 예외 | 불변 조건: **push·PR·원격 갱신 없음** AND **ref 변경 명령(commit·merge·reset)의 HEAD ∉ trunk**(HEAD = 통합·태스크·Lite 핫픽스 브랜치). 이 조건에서 `rp-dev`·`harness-dev.md` 명시 로컬 git 명령은 `rp-ship` 경유 예외: 커밋·`--no-ff` 머지·`merge origin/[base]`/`merge <통합브랜치>` 반영·`reset --merge`·`git rm`. 원격 무영향 관리 명령(`worktree add/remove/prune`·`branch -d`(대상 ∉ trunk)·`checkout --` 원복·`info/exclude` 갱신)은 메인 클론 실행 허용, 메인 클론 커밋 금지. 원격 반영은 `rp-ship` 단독. 절대 규칙 1줄에 불변 조건 직접 명시 + 명령 목록은 `harness-dev.md` 브랜치 전략 표(SSOT) |
| 예시 교체 | `rp-ship.md` museum-finder 구 예시 → 케이스 판정표 |
| 점수 단위 | 0.5 → **0.1점 단위**. 자동 선택 임계값 9.0·요청 상충 감점 -0.5 **유지**. CLAUDE.md 예시 점수 0.1 단위 교체 |
| 기각 대안 | (1) 구 방식(태스크 브랜치별 PR, 앵커 = base) 유지 — 병렬 로컬 머지 흐름과 상충, PR·CI 횟수 증가 (2) parent 기록 없이 `merge-base` 로 base 추론 — 다중 후보 모호성 (3) 항상 repo default 사용 — 중첩 통합·develop 레포 미지원 |
| 비-스코프 | 서브레포 기존 `docs/tasks.md` 일괄 이관(미표기 = 기본 체인으로 동작). 진행 중 통합 브랜치의 `tasks.md` 는 통합 브랜치에만 커밋되므로 base 에는 머지된 앵커만 존재 — 미머지 구 앵커 + Lite 오채택 별도 검사 불요(신규 흐름 한정, 레거시 레포는 기존 동작 = 5d). Lite 트랙은 stale 앵커 문서 정리(rp-ship "앵커 정리") 생략 — Lite `tasks.md` 무갱신 우선. 감지 소스 3(repo default)과 기본 체인 통일 — 앵커 부재 경로의 기존 동작 유지. 0.1 단위에서 9.0 vs 8.9 근소 차 자동 선택 — 사용자 "기준 유지" 결정 |

### 케이스 판정표 (검증 기준)

| # | head | 앵커 / 상황 | 결과 base |
|:-:|------|------|-----------|
| 1 | `feat/x` | `feat/x (← main)` | `main` |
| 2 | `feat/x` | `feat/x` (parent 미표기) | 기본 체인 |
| 3 | `feat/x` | `feat/x (← feat/p)`, `feat/p` 원격 존재·미머지 | `feat/p` (stacked) |
| 3a | `feat/x` | `feat/x (← feat/p)`, `feat/p` 원격 존재·trunk 포함 | stale → 기본 체인 + 통지 |
| 3b | `feat/x` | `feat/x (← feat/p)`, 원격 삭제·merged PR SHA trunk 포함 | stale → 기본 체인 + 통지 |
| 3c | `feat/x` | `feat/x (← feat/p)`, 원격 삭제·최신 PR 미머지/0건 | fail-closed |
| 3d | `feat/x` | `feat/x (← feat/p)`, 원격 존재·trunk 와 동일 tip·merged PR 없음 | `feat/p` |
| 4 | `feat/x` | `feat/x (← feat/x)` | fail-closed (parent == 앵커, ② 선검사) |
| 4b | `feat/x` (미push) | `feat/x (← main)` | `main` (앵커 원격 검사 생략) |
| 5 | `feat/y` | `main` | `main` |
| 5b | `feat/y` | `main`, develop 존재·main 포함 | `main` (trunk 앵커 stale 생략) |
| 5c | `hotfix/z` (Lite) | base 에 잔존 `feat/x (← main)`, `feat/x` 머지·원격 삭제 | 기본 체인 + 통지 (삭제 브랜치 판정) |
| 5d | `feat/T-02` (레거시 구 방식) | `feat/mvp-v1`, 원격 존재·미머지 | `feat/mvp-v1` (기존) |
| 6 | `main` | `feat/x` | fail-closed (head ∈ trunk) |
| 6b | `develop` | 수동 `--base main` | `main` (오버라이드, (2) 면제) |
| 7 | 메타 PRD 분기 | — | `main` (기존 분기 0) |

## 영향 파일

| 파일 | 변경 |
|------|------|
| `docs/skills/rp-ship.md` | PR base 감지: head 판정·head = 앵커 분기·parent 파싱·parent stale·기본값 단일화·fail-closed 추가, 예시 → 케이스 판정표 |
| `docs/harness-absolute-rules.md` | PR base 게이트 요약(head = 앵커·기본값 단일화·fail-closed) + `rp-ship` 경유 조항 로컬 git 예외 참조 |
| `docs/harness-dev.md` | 브랜치 전략 표 로컬 git 예외(SSOT) + 태스크 분해 앵커 parent 표기 규칙 |
| `docs/skills/rp-dev.md` | 진입 4단계 앵커 `(← <base>)` 기록(신규 생성 시), 6단계 재진입 parent 채택·stale 판정 |
| `docs/skills/rp-task.md` | 앵커 헤더 parent 는 `rp-dev` 기록 명시 |
| `CLAUDE.md` | Interaction 0.1점 단위 + 예시 점수 |
| `AGENTS.md`, `GEMINI.md`, `docs/skills/rp-specify.md` | 0.1점 단위 |
| `.codex/skills/`, `.agents/skills/` | `sync-skills.py` 동기화 산출물 |

## 롤백 전략

| 단계 | 절차 |
|------|------|
| 1 | `git revert <merge-commit>` |
| 2 | `python3 scripts/sync-skills.py --sync-claude-links` 후 `--check` |
| 3 | 하위 호환: 기존 앵커 정규식 캡처는 `(← parent)` 접미사 무영향 → 서브레포 `docs/tasks.md` 원복 불필요 |
| 4 | 롤백 후 OPEN 상태 통합 → parent PR 은 `rp-ship --base <X>` 수동 오버라이드로 유지하거나 닫음 |
| 5 | revert 후 head = 앵커 PR 은 구 규칙상 `--base <head>` 재감지 → 수동 `--base` 지정(구 규칙 base = head 는 PR 생성 자체 실패로 차단) |
| 6 | revert 시 parent 미표기 기본값이 `main` 으로 복귀 — develop 레포의 OPEN 통합 PR 은 `--base` 수동 지정 |

## 검증

| 항목 | 방법 |
|------|------|
| 분기 정의 | 케이스 판정표 16건을 `rp-ship.md` 규칙으로 판정 시 표와 일치 (리뷰 서브에이전트 시뮬레이션) |
| 예외 정합 | 절대 규칙 `rp-ship` 경유 조항 ↔ `harness-dev.md` 브랜치 전략 표 ↔ `rp-dev.md` 로컬 git 명령 일치 |
| 기본값 단일화 | `rp-ship.md`·절대 규칙에 "미표기 시 `main`" 잔존 0건 |
| 0.5점 잔존 | `grep -rn "0.5점 단위"` 0건(PRD·research 제외) |
| 동기화 | `python3 scripts/sync-skills.py --check` 통과 |
| CI | lint-docs(500줄·내부 링크) 통과 |
| 사후 관찰 | 다음 서브레포 병렬 개발 ship 사이클에서 최종 PR `--base` 결과 확인 |
