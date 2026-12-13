# PRD: 병렬 개발 규칙 후속 보완 (PR #95 `rp-pr-review` 반영)

**상태:** Approved ([4] 8.89 · [5] 8.80 · [9-코드] 8.86)
**유형:** 하네스 메타 변경

---

## 변경 이유

PR #95(비충돌 태스크 최대 2병렬 개발 + 연관관계 기반 태스크 분해) 머지 직후 수행된 `rp-pr-review` 독립 리뷰에서 확인된 Medium 3건(Lite 범위 과확장·`.gitignore` 부재 데드락·Git 중복 체크아웃 충돌)과 동일 PR 유래 Low 3건(문서·스킬 정합 누락)을 해소한다.

| # | 심각도 | 문제 | 근거 |
|:-:|:------:|------|------|
| 1 | Medium | `하네스 메타 레포 적용 외`를 `하네스 메타 레포·Lite 트랙 적용 외`로 일괄 확장해, 병렬 임시 워크트리뿐 아니라 Lite 트랙의 통합 워크트리·베이스 감지·`git fetch origin`까지 면제돼 기존 정책(`harness-absolute-rules.md:118`, `rp-ship.md:186`)과 충돌 | `docs/harness-absolute-rules.md:119`, `docs/harness-dev.md:26`, `docs/skills/rp-dev.md:17` |
| 2 | Medium | 기존 서브레포 `.gitignore`에 `worktrees/`가 없어 `check-ignore -q worktrees/`가 실패할 때 메인 클론 `.gitignore` 수정만 유도하면 메인 클론 clean 불변식·`base` 직접 수정 금지 규칙과 데드락 발생 | `docs/harness-dev.md:33-35, 121`, `docs/skills/rp-dev.md:19, 23, 47` |
| 3 | Medium | 부분 완료 `Wave` 재진입·`/rp-dev T-XX` 시 dirty 임시 워크트리를 보류한 채 순차 체크아웃/`worktree add`를 지시하면 Git 동일 브랜치 중복 체크아웃 오류(`already used by worktree`)가 나고, 임시 워크트리 재개 시 순차 `Wave`에 `worktree remove`가 누락됨 | `docs/harness-dev.md:39, 112, 136, 157`, `docs/skills/rp-dev.md:24, 32-39, 79` |
| 4 | Low | `docs/harness-workflow.md:76`에서 갱신한 `[7]→[8]` 중단 조건이 오케스트레이터 스킬 `docs/skills/rp-workflow.md:37`에 미동기화됨 | `docs/skills/rp-workflow.md:37` vs `docs/harness-workflow.md:76` |
| 5 | Low | 잔여 태스크 임시 워크트리(`-T-*`) 정리 보류 기준이 통합 워크트리와 묶여 "미커밋·미푸시"로 기재돼 로컬 전용 태스크 브랜치에 대한 오판 위험 존재 (`rp-ship` `--delete-branch` 직후 원격 ref 소실 대응도 필요) | `docs/harness-dev.md:40`, `docs/skills/rp-ship.md:64, 188-189` |
| 6 | Low | `docs/harness-dev.md:59` 내부 참조(`§충돌·실패 처리`)와 실제 127행 제목(`### 충돌·실패·재진입 처리`) 불일치 | `docs/harness-dev.md:59, 127` |

**사용자 가치:** 기존 서브레포·Lite 트랙·중단 후 재진입 환경에서도 병렬/순차 워크트리 규칙이 데드락·Git 제약 오류·미구현 태스크 오스킵 없이 그대로 실행되도록 완결한다.

## 결정 사항

| # | 항목 | 결정 | 기각 대안 (A/B/C/D) | 근거 유형 |
|:-:|------|------|----------------------|-----------|
| 1 | Lite 트랙 워크트리 범위 | **(A) 사용자 결정:** 워크트리 격리·`rp-dev` 진입 절차(베이스 감지·fetch·통합 워크트리) 적용 외는 **`하네스 메타 레포 적용 외`**로 복원하고, **Lite 트랙은 병렬 `Wave`(태스크 임시 워크트리)만 적용 외**로 한정한다. `가정:` Lite 트랙은 통합 워크트리에서 단일 핫픽스 브랜치(별도 `T-XX` 서브브랜치·임시 워크트리 없음)로 직접 구현하며, 기존 프로젝트에 과거 `docs/tasks.md`가 있어도 참조·갱신하지 않는다 | (B) Lite 트랙을 워크트리 전체에서 제외(메인 클론 직접 작업·`harness-absolute-rules.md:118` 충돌) / (C) Lite 트랙도 병렬 허용(단일 태스크 트랙 목적 위반) / (D) `docs/tasks.md` 파일 존재 시 갱신(기존 프로젝트 과거 `tasks.md` 오갱신 위험) | 사용자 결정 (PR #95 후속 승인) + 엔지니어 판단 |
| 2 | `.gitignore` 미등록 시 데드락 해소 | **(A) 사용자 결정:** `check-ignore -q worktrees/` 실패 시 선행 PR(a) 또는 `.git/info/exclude` + 통합 워크트리 `.gitignore` 반영(b)으로 데드락을 해소한다. `가정:` `rp-workflow` 무승인 자동 진행 원칙에 따라 **기본 자동 경로는 (b)**(로컬 exclude 추가 → `check-ignore` 재확인 → 1줄 통지 + 통합 워크트리 `.gitignore` 반영·초기 커밋)로 실행하되, `.gitignore` 수정 불가 저장소이거나 `check-ignore` 재확인까지 실패(`!worktrees/` 부정 패턴 등)하면 **fail-closed 중단 후 경로 (a) 선행 PR을 안내**한다 | (B) 메인 클론 `.gitignore` 직접 커밋(`base` 직접 수정 금지 위반) / (C) 메인 클론 `.gitignore` 미커밋 허용(검사 ① clean 불변식 파괴) / (D) 매번 중단·사용자 질의 강제(자동 진입 원칙 저해) | 사용자 결정 + 엔지니어 판단 |
| 3 | 재진입·잔여 `-T-*`·미머지 브랜치 분기 | **(A) 사용자 결정:** dirty 임시 워크트리 직접 재사용과 미머지 브랜치 순차 체크아웃을 분리해 Git 중복 체크아웃 오류를 해소한다. `가정:` **정리 안전성 판정**(`clean && git -C <임시워크트리> rev-list --count <통합브랜치>..HEAD == 0`)과 **`Done` 스킵 판정**(`docs/tasks.md` 상태 `Done` 여부)을 분리해 4상태 배타 분기로 정의하고, 사용자 선택지를 `이어서 진행 / 확인 후 폐기·재생성 / 중단`으로 통일한다(자동 `--force`/`-D` 금지; 사용자 명시 확인 후에만 해당 `-T-XX` 한정 `--force`/`-D` 허용) | (B) clean+0커밋 워크트리를 일괄 `Done` 스킵(커밋 전 중단 태스크 누락) / (C) 보류 상태에서 통합 워크트리 체크아웃 강행(Git `already used by worktree` 오류) / (D) `stash` 허용(임시 워크트리 삭제 시 고아 stash 잔존) | 사용자 결정 + 엔지니어 판단 |
| 4 | PR #95 유래 Low 3건 및 용어 통일 | **(A) 가정:** 같은 PR #95 리뷰의 Low 3건(`rp-workflow.md:37` 동기화, `-T-*` 정리 기준 `<통합브랜치>..HEAD` 및 `rp-ship` `origin/<base>..HEAD` 구분, `harness-dev.md:59` 섹션명 통일)과 `미완료(dirty·미머지) 워크트리 잔존` 용어 통일을 P1으로 동반 반영한다 | (B) Medium 3건만 반영하고 `rp-workflow.md`·`rp-ship.md` 드리프트 방치 / (C) Low 3건 별도 PR 분리(`harness-code-review.md` "Low만으로 후속 PR 생성 금지" 위반) / (D) 코드/스크립트 변경 확장(요청 범위 초과) | 엔지니어 판단 |

## 스코프 · 경계 · 예외 분기

- **In-Scope:**
  - `docs/harness-absolute-rules.md:119`
  - `docs/harness-dev.md:26, 33, 35, 39-40, 59, 112, 136, 144, 157, 161`
  - `docs/harness-workflow.md:76`
  - `docs/skills/rp-dev.md:17, 19, 23-24, 30, 32-39, 64, 79`
  - `docs/skills/rp-ship.md:188-189`
  - `docs/skills/rp-workflow.md:37`
  - 3런타임 스킬 동기화(`.codex/skills/`·`.agents/skills/`의 `rp-dev`·`rp-ship`·`rp-workflow`)
- **Out-of-Scope:**
  - `CLAUDE.md`·`AGENTS.md`·`GEMINI.md`·`README.md` 변경(신규 개념·CLI 변경 없음, 바이트 예산 유지), `scripts/` 코드 변경, 병렬 상한(최대 2개)·`소유 경로` 규칙 변경, 기존 로컬 미커밋 `.claude/settings.json` 수정
- **예외·실패 모드 분기:**

| 시나리오 | 감지 | 대응 |
|---------|------|------|
| Lite 트랙 진입(기존 프로젝트 과거 `docs/tasks.md` 존재 여부 무관) | `rp-amend` Lite 트랙 라우팅 | `rp-dev` 진입 절차(베이스 감지·`fetch`·통합 워크트리 생성)는 정상 수행하되 병렬 `Wave`·임시 워크트리·`T-XX` 서브브랜치 생성 없이 통합 워크트리 단일 브랜치에서 순차 구현·검증. **`docs/tasks.md`는 파일 존재 여부와 무관하게 참조·갱신하지 않음** (Full 트랙에 해당 태스크가 등록된 경우에만 갱신) |
| `.gitignore`에 `worktrees/` 미등록 | `git -C "<서브레포 루트>" check-ignore -q worktrees/` 실패 | 기본 자동 경로 **(b)**: `(cd "<서브레포 루트>" && EXCLUDE=$(git rev-parse --git-path info/exclude) && mkdir -p "$(dirname "$EXCLUDE")" && (grep -qxF 'worktrees/' "$EXCLUDE" 2>/dev/null \|\| printf '\nworktrees/\n' >> "$EXCLUDE"))` 실행 후 `check-ignore -q worktrees/` 재확인 + 사용자에게 1줄 통지. 재확인 실패(`.gitignore`의 `!worktrees/` 부정 패턴 등) 또는 `.gitignore` 수정 불가 저장소는 **fail-closed 중단 + 경로 (a) 선행 PR 안내** |
| 신규 통합 워크트리 생성 시 `base` `.gitignore`에 `worktrees/` 미포함(직전 실행의 `info/exclude` 잔존 포함) | `git -C "<통합워크트리>" check-ignore -v worktrees/` 출력 출처가 `.gitignore`가 아닌 경우(`info/exclude` 등 — 기존 `/worktrees/`·`worktrees` 중복 추가 방지) | 초기 동기화 커밋에 `.gitignore` `worktrees/` 추가(EOF 개행 포함, idempotent)를 함께 반영. 이관할 `[2]~[6]` 산출물이 0건(Lite·재진입 등)이어도 `.gitignore` 단독 초기 커밋으로 clean 복원 |
| 재진입 상태 ①: `-T-XX` 워크트리 존재 + `clean` + `rev-list --count <통합브랜치>..HEAD == 0` | `git -C "<임시워크트리>" status --porcelain` 빈 값 AND `rev-list == 0` | 안전 제거(`worktree remove` + 해당 로컬 빈 브랜치 `git -C "<통합워크트리>" branch -d <브랜치>` + 필요 시 `worktree prune`). **`Done` 스킵은 `docs/tasks.md` 상태 `Done`(또는 `<통합브랜치>` 머지 커밋 확인)일 때만** — `Todo`/`In Progress` 미착수 0커밋 태스크는 정리 후 **정상 실행(스킵 금지)** |
| 재진입 상태 ②: `-T-XX` 워크트리 존재 + 미완료(`dirty` 또는 `git -C "<임시워크트리>" rev-list --count <통합브랜치>..HEAD > 0`, `<통합브랜치>` 부재 시 `origin/<base>` fallback) | status 비어 있지 않음 OR `rev-list > 0` | 자동 제거 보류 + 사용자 선택(`이어서 진행 / 확인 후 폐기·재생성 / 중단`). **이어서 진행** 시 `worktree add`·통합 체크아웃 없이 **기존 임시 워크트리를 직접 재사용**하고, 단독 순차 재개여도 머지·검증 직후 `worktree remove` 필수. **확인 후 폐기·재생성** 시 사용자 명시 확인 후에만 해당 `-T-XX` 한정 `worktree remove --force` + `branch -D` 실행(자동 `--force`/`-D` 금지) |
| 재진입 상태 ③: 임시 워크트리 없이 미머지 로컬 브랜치(`feat/T-XX-[slug]`)만 존재 | `git show-ref --verify refs/heads/feat/T-XX-[slug]` 존재 AND `rev-list --count <통합브랜치>..feat/T-XX-[slug] > 0` | 덮어쓰기·자동 `-D` 금지 + 사용자 선택(`이어서 진행 / 확인 후 폐기·재생성 / 중단`). 단일 순차 이어서 진행은 통합 워크트리 `git checkout feat/T-XX-[slug]`(임시 워크트리 미생성), 병렬 복귀는 `worktree add <경로> <브랜치>` 후 머지 직후 `worktree remove` |
| 재진입 상태 ④: 임시 워크트리 없이 0커밋 빈 로컬 브랜치만 잔존(`Todo`/`In Progress`) | 로컬 브랜치 존재 AND `rev-list == 0` | 통합 워크트리에서 `git branch -d feat/T-XX-[slug]` 안전 정리 후 정상 실행(`branch already exists` 방지) |
| `rp-ship` PR 머지 후 워크트리 정리(`--merge --delete-branch` 직후) | 원격 `origin/<통합브랜치>` 이미 삭제됨 | **0. 선행:** `git -C "<서브레포 루트>" fetch origin` 실행(실패 시 fail-closed 제거 보류 + 사용자 알림). **① 잔여 `-T-*` 선점검:** `clean` AND `git -C "<임시워크트리>" rev-list --count <통합브랜치>..HEAD == 0`(`<통합브랜치>` 부재 시 최신 `origin/<base>..HEAD`)이면 `worktree remove`, 아니면 보류+알림. **② 통합 워크트리 점검:** `clean` AND `git -C "<통합워크트리>" rev-list --count origin/<base>..HEAD == 0`이면 `worktree remove`+`worktree prune`, 아니면 보류+알림(`--force` 금지) |

## 우선순위 · 구현 순서

1. **P0 (Medium 3건 해소):** `docs/harness-absolute-rules.md` · `docs/harness-dev.md` · `docs/skills/rp-dev.md`의 Lite 범위 한정, `.git/info/exclude` + 통합 워크트리 `.gitignore` 데드락 해소, 재진입 4상태 분리·선택지 통일·순차 `Wave`/완료 체크 정합화 반영
2. **P1 (Low 3건 · 용어 통일 · 3런타임 스킬 동기화):** `docs/harness-dev.md:40,59,144,161` · `docs/harness-workflow.md:76` · `docs/skills/rp-dev.md:64` · `docs/skills/rp-ship.md:188-189` · `docs/skills/rp-workflow.md:37` 정리 후 `python3 scripts/sync-skills.py --sync-claude-links` 실행

단일 PR(`feat/harness-parallel-dev-followup`)로 일괄 ship한다.

## 영향 파일

| 파일 | 역할·변경 내용 |
|------|---------------|
| `docs/harness-absolute-rules.md` | 119행: 워크트리 격리 적용 외를 `하네스 메타 레포 적용 외`로 복원하고 Lite 트랙 예외를 병렬 임시 워크트리로 한정 |
| `docs/harness-dev.md` | 26행 Lite 범위 한정 · 33행 `check-ignore` 기본 (b) `.git/info/exclude`+재확인 fail-closed/(a) 선행 PR · 35행 신규 통합 워크트리 `check-ignore -v` 출처 기반 `.gitignore` `worktrees/` 초기 커밋(0건 시 단독 커밋) · 39~40행 선행 `fetch origin`+`-T-*`(`<통합브랜치>..HEAD`)·통합 워크트리(`origin/<base>..HEAD`) 정리 기준 및 선택지 통일 · 59행 `§충돌·실패·재진입 처리` · 112행 순차 `Wave`(Lite 단일 브랜치·`docs/tasks.md` Full 등록 시만·상태 ② 재사용 시 `worktree remove`) · 136행 재진입 4상태 분리·명시 확인 폐기 경계 · 144·161행 `미완료(dirty·미머지) 워크트리 잔존` · 157행 체크리스트 `직렬 머지(태스크 브랜치 사용 시)`·`임시 워크트리 사용 시`·`Full 등록 시` |
| `docs/harness-workflow.md` | 76행: `[7]→[8]` 중단 조건을 `빌드·테스트 실패·충돌 한도 초과·미완료(dirty·미머지) 워크트리 잔존`으로 정합화 |
| `docs/skills/rp-dev.md` | 17행 Lite 적용 범위 한정 · 19행 `check-ignore` 데드락 해소 · 23행 초기 동기화 `.gitignore` 반영 · 24행 재진입 4상태·선택지 통일 · 30행 순차 `Wave` 조건(Lite 추가)·Lite `docs/tasks.md` 무참조 · 32~39행 순차 `Wave` 상태 ② 재사용/Lite 단일 브랜치 · 64행 미완료 워크트리 잔존 · 79행 체크리스트 정합(`직렬 머지(태스크 브랜치 사용 시)` 포함) |
| `docs/skills/rp-ship.md` | 188~189행: 선행 `fetch origin`(실패 시 fail-closed 보류) → 잔여 `-T-*` 선점검(`clean` + `<통합브랜치>..HEAD == 0`, 부재 시 `origin/<base>..HEAD`) → 통합 워크트리(`clean` + `origin/<base>..HEAD == 0`) 정리 기준 구분 |
| `docs/skills/rp-workflow.md` | 37행: `[7] /rp-dev` 중단 조건을 `빌드·테스트 실패·충돌 한도 초과·미완료(dirty·미머지) 워크트리 잔존`으로 `harness-workflow.md:76`과 동기화 |
| `.codex/skills/rp-{dev,ship,workflow}/SKILL.md` · `.agents/skills/rp-{dev,ship,workflow}/SKILL.md` | `scripts/sync-skills.py --sync-claude-links` 자동 동기화 산출물 |

## 검증

- **자동화·로컬 CI (머지 전):**
  - 필수 파일 존재, 전 `.md` ≤500줄, 바이트 예산(`GEMINI.md` ≤24,000B / 합산 ≤36,000B), 내부 링크 깨짐 0건, 서브레포 직접 마크다운 링크 0건, 민감 정보 스캔 0건
  - `python3 scripts/sync-skills.py --check`, `python3 scripts/sync-codex-skills.py --check`, `python3 scripts/sync-skills.py --self-test`, `python3 scripts/token-usage.py --self-test`, `python3 .agents/hooks/sync-rp-skills.py --self-test` 전부 exit 0
  - 교차 정합 grep: `docs/harness-absolute-rules.md`·`docs/harness-dev.md`·`docs/skills/rp-dev.md`에서 `하네스 메타 레포·Lite 트랙 적용 외` 0건, `docs/harness-workflow.md:76`↔`docs/skills/rp-workflow.md:37`(+ `.codex`/`.agents` 변환본) 중단 조건 일치, `docs/harness-dev.md:59` 섹션 제목 일치 확인
- **독립 리뷰 (머지 전):**
  - Antigravity `invoke_subagent`(`TypeName: "self"`) `[4]` 기획 리뷰 ∥ `[5]` 엔지니어링 리뷰 병렬 통과(각 평균 ≥8.0, 최저 ≥7)
  - `[9-코드]` 코드 리뷰 통과(평균 ≥8.0, 최저 ≥7; 하네스 메타 변경이므로 인프라 축 skip)
- **사용자 검증 게이트 (머지 전 `/tmp` git 드라이런 실측):**
  - `/tmp` 임시 git 저장소(로컬 bare `origin` 포함, 실행 후 즉시 삭제, `.gitignore`에 `worktrees/` 미포함 상태로 시작)에서 7개 시나리오 실측:
    1. `check-ignore -q worktrees/` 실패 → `.git/info/exclude` 추가 후 `check-ignore` 통과 + 메인 클론 clean 유지 + `!worktrees/` 부정 패턴 시 재확인 fail-closed 탐지 + 통합 워크트리 `.gitignore` 단독 초기 커밋 확인
    2. clean + 0커밋 + `Todo` 상태 `-T-01` 빈 임시 워크트리·빈 브랜치 안전 정리(`worktree remove` + `branch -d`) 후 동일 브랜치명 재생성 성공(오스킵·`already exists` 오류 0건)
    3. dirty `-T-02` 임시 워크트리 존재 시 직접 재사용→커밋→직렬 머지→`worktree remove` 확인(중복 체크아웃 오류 0건)
    4. 미완료 `-T-03` 사용자 명시 확인 후 해당 대상 한정 `worktree remove --force` + `branch -D` 폐기·재생성 확인
    5. 임시 워크트리 없이 미머지 로컬 브랜치만 남았을 때 통합 워크트리 `git checkout feat/T-04` 순차 재개 확인
    6. clean이지만 `<통합브랜치>` 미머지 커밋 보유 `-T-05`의 `git -C <임시워크트리> rev-list --count <통합브랜치>..HEAD > 0` 탐지(detached HEAD 포함) 및 머지 후 0건 정리 확인
    7. `rp-ship` PR 머지·원격 `<통합브랜치>` 삭제 시뮬레이션 후 **선행 `fetch origin`** → `-T-*` 선점검(`<통합브랜치>` 부재 fallback `origin/main..HEAD` 포함) → `git -C "<통합워크트리>" rev-list --count origin/main..HEAD == 0` 검증 → 통합 워크트리 제거 확인
  - 합격선: 명령 오류 0건 및 문서 기재 절차와 100% 일치(불일치 시 문서 즉시 보정).

## 롤백 전략

- **배포 순서 · 선행 작업:** 선행 외부 작업 없음. 문서 수정 → `python3 scripts/sync-skills.py --sync-claude-links` → `python3 scripts/sync-skills.py --check` → 단일 PR 머지 순으로 반영.
- **양방향 롤백:** 단일 PR(`feat/harness-parallel-dev-followup`) `git revert`로 6개 문서·6개 변환본만 즉시 원복 가능(코드·스키마·데이터 변경 없음, 양방향 100% 호환).
- **재배포 없이 끄는 방법 (적용 범위 구분):** `<서브레포 루트>/CLAUDE.md`에 `병렬 개발: 비활성` 1줄 추가 시 **병렬 임시 워크트리**만 즉시 순차 복귀한다. Lite 통합 워크트리 진입 및 `.git/info/exclude` 경로 (b) 자체의 원복이 필요하면 단일 PR `git revert`를 사용한다.
- **이상 판정 기준:** CI `lint-docs` 실패, `sync-skills.py --check` 실패, 또는 실사용 시 `.git/info/exclude`·재진입 4상태·`rp-ship` 정리에서 Git 오류가 재현되면 즉시 수정 또는 PR revert.
