---
description: '[11] 커밋·PR·CI·자동머지·배포. 수동 git/gh 우회 금지, 반드시 이 스킬 경유'
argument-hint: '[브랜치명] [변경 요약]'
---

# rp-ship

커밋 → PR → CI 확인 → **자동 머지(가드 3종 AND)** → 배포.

## 트리거

- 산출물 보고 후 자동 시작 (사용자 승인 단계 없음)
- `/rp-ship` 명령

## 절차

### 자동 수행
0. **PR base 결정 (fail-closed)**: 아래 "PR base 자동 감지" 섹션에 따라 감지. 비정상 상태는 ship 중단 후 사용자 확인 요구.
1. **커밋**: 변경 파일만 `git add` + `git commit`
2. **README 확인**: 푸시 전 README.md 가 이번 변경과 어긋나는지 확인하고, 어긋나면 수정 후 커밋 (아래 "README 확인")
3. **푸시**: `git push -u origin [branch]`
4. **PR 상태 확인**: `gh pr list --head [branch] --state all --json number,state,baseRefName`
   - OPEN PR 존재 + base 일치 → 해당 PR 재사용
   - OPEN PR 존재 + base 불일치 → `gh pr edit <num> --base <detected-base>` 로 보정 후 **CI 재실행 대기** (base 변경은 diff 범위 재정의. 자동 머지 가드는 재실행된 CI 통과를 다시 확인)
   - MERGED/CLOSED만 존재하거나 PR 없음 → 신규 PR 생성
5. **PR 생성/재사용**: `gh pr create --base <detected-base> ...` (제목 + 변경 요약 + 테스트 계획 + **PRD 요약 `<details>` 블록 본문에 처음부터 포함**)
   - PRD 유형별 추출 섹션:
     - Full PRD: `## 문제·맥락` + `## 기능 요구사항`
     - 간소 PRD (메타·Lite): `## 변경 이유` + `## 영향 파일` + `## 검증` — `## 롤백 전략`은 PRD 원본에 보존하되 PR 본문 추출 제외(의도, 운영자 내부 자료). SSOT: [`../harness-ship.md`](../harness-ship.md) "PR 생성 시 PRD 요약 본문 포함" 표
   - **인프라 리뷰 노트**: 인프라 축 실행 시 PR 본문에 별도 섹션 추가 — (1) 판정 요약(BLOCK/ASK/WARN 건수) (2) 자문 지적 (3) 인프라 선행 작업 체크리스트. **식별 정보 일반화 의무**(호스트·계정·내부 IP 금지, 인덱스·토픽명은 역할 기술로 치환) — SSOT: [`../harness-infra-review.md`](../harness-infra-review.md) "PR 본문 인프라 리뷰 노트"
   - 추출 검증: 필수 섹션 중 하나라도 PRD에서 누락 시 PR 생성 차단 + 사용자 보고
   - **재사용 PR**: 단계 4 에서 OPEN PR 재사용 시, 기존 본문에 PRD 요약 `<details>` 블록 부재면 `gh pr edit <num> --body` 로 보강 (정책 변경 이전에 생성된 PR 대응). 보강 실패 시 ship 중단
   - PRD 디렉토리 영구 보존 — 별도 정리 commit 금지 (CI 재실행 비용 차단)
   - **신규 PR 생성 시에만** [`rp-pr-review.md`](rp-pr-review.md)(하네스 사본) 1회 호출 — 생성 URL + `연동` 표식 전달(Low 생략 모드), 리뷰어 백그라운드 발사 후 단계 6·7 병행, **단계 8 머지 전 결과 출력**(최대 30분). 결과는 출력만 — 반영·머지 중단·가드 영향 없음. 재사용 PR 미호출
### 컨플릭트 선행 가드 (CI 대기 이전 필수)
6. **컨플릭트 선검사·해소** — 가드 (a) CI 대기 **이전에** 실행한다. 컨플릭트가 있으면 `pull_request` 기반 체크가 트리거되지 않아 가드 (a)의 `gh pr checks --watch` 가 무한 대기·오판하므로 선행한다. 상세 절차는 아래 "컨플릭트 선행 가드" 섹션 SSOT. (실제 CI 통과 대기는 가드 (a)에서 수행 — 본 단계는 머지 가능 상태만 확정)

### 자동 머지 (가드 3종 AND)
7. **자동 머지 안전 가드** — 단계 6 컨플릭트 선행 가드 통과 후, 모두 충족 시에만 진행:
   - (a) **⛔ CI 모든 체크 SUCCESS — 동기 검증 의무 (3단계 강제)**
     - **CI 있음**(`.github/workflows/` 1건 이상): 아래 3단계 **모두 통과 전에는 `gh pr merge` 호출 자체 금지**
       1. `gh pr checks <num> --watch` 종결 대기 (모든 체크가 종결 상태로 진입할 때까지 blocking)
       2. 종결 후 `gh pr checks <num>` 재호출 → **exit 0**
       3. 재호출 출력에 `pending`·`queued`·`in_progress`·`fail` 단어 **0건** (검증 grep)
     - **CI 없음**(`.github/workflows/` 0건): (a) **통과로 취급** — 사용자 질문·통지 없이 (b)(c) 만 평가 후 진행
   - (b) PR base 자동 감지 또는 메타 분기 결과 정상 (fail-closed 통과)
   - (c) `gh pr view <num> --json mergeable` 가 `MERGEABLE`

   **하나라도 실패 → 자동 머지 중단 + PR 상태 OPEN 유지 + 사용자 즉시 보고**. 사용자가 "그냥 가" 등 강제 진행 지시해도 정책 유지 (비상 탈출구는 `RP_SHIP_MANUAL=1` 환경변수 단 1가지).

   **⛔ 절대 금지 패턴 (어떤 형태로도)**:
   - `gh pr merge --auto`, `gh pr merge --auto --squash`, `gh pr merge --auto --merge` 등 `--auto` 가 포함된 모든 호출
   - `gh pr merge --admin`, `--no-verify` 우회
   - 가드 통과 전 `gh pr merge` 호출 (3단계 검증 누락)

   **⛔ 위반 시 즉시 revert + 회고 의무**: CI 미통과 상태에서 머지 발생 시
   1. 즉시 `git revert <merge-sha>` 으로 revert PR 생성 → 즉시 머지 (revert 자체는 가드 통과 검증 후)
   2. 배포 진행 중이면 `gh run cancel <run-id>` 로 배포 중단 / 이미 배포 완료면 롤백
   3. `docs/research/<YYYYMMDD>_merge_violation_<feature>.md` 회고 노트 작성 (위반 경위 + 회귀 가드 추가안)

   **사례** (회귀 방지 트래커): museum-finder PR #274 r1 / #294 / #225 / #296 — 모두 `--auto` 단독 호출로 인프라 결손 환경(Free + private)에서 즉시 머지 fallback 발생.

### 머지·배포
8. **머지 실행**: `gh pr merge <num> --merge --delete-branch` (전략 `--merge` 고정, **`--auto` 금지** — 가드 (a) 는 단계 7 에서 동기 검증 완료 후 호출이라 즉시 머지)
9. **배포 확인**: 배포 워크플로우 완료 대기 + 결과 보고

### 비상 탈출구

환경변수 `RP_SHIP_MANUAL=1` 설정 시 자동 머지 비활성. CI 통과 후 PR URL 보고 → 사용자 승인 대기 → 승인 시 `gh pr merge <num> --merge --delete-branch`. 위험 PR·실험적 변경 시 사용.

## 컨플릭트 선행 가드

CI 대기(가드 a) **이전**에 베이스와의 머지 컨플릭트를 검사·해소한다. 컨플릭트가 있으면 `pull_request` 기반 체크가 트리거조차 안 돼 `gh pr checks --watch` 가 무한 대기·오판하기 때문이다.

### 검사 절차

`gh pr view <num> --json mergeable,mergeStateStatus` 조회 → `UNKNOWN`(비동기 계산 중)이면 **2~3초 간격 재폴링(최대 5회)** 후 확정, 5회 후에도 `UNKNOWN`이면 **fail-closed**(중단+보고). `MERGEABLE` → 가드 (a) 진행 / `CONFLICTING` → 아래 자동 해소.

### 자동 해소

작업자가 직접 해소한다 (자동 머지 우회 아님 — head 브랜치 내 충돌 정리).

| 단계 | 내용 |
|------|------|
| 머지 | `git fetch origin` 후 `git merge origin/<base>` (head 브랜치에서). **rebase·force-push 금지** |
| 해소 범위 | lockfile·import 순서·문서 등 **명백히 안전한 기계적 충돌만** 자동 해소 |
| 중단 조건 | 동일 함수/로직이 양쪽에서 갈리는 등 **의미 불확실한 충돌** → 자동 해소 금지, 머지 abort(`git merge --abort`) + 충돌 파일·구간 사용자 보고 |
| 재푸시 | 해소 커밋 후 `git push` |
| 재평가 | 재푸시 후 가드를 **처음부터 재평가**(컨플릭트 재검사 → CI 대기 → mergeable) |
| 횟수 제한 | 자동 해소는 ship 사이클당 **최대 1회**. 2회째 컨플릭트 → 베이스 급변 신호로 보고 + 중단 |

## PR base 자동 감지

PR 생성/리타깃 전 **통합 브랜치 선언을 감지**해 `--base` 에 주입. `gh pr create` 기본값(레포 default branch)에 의존 금지.

**용어:** **head** = `rp-ship` 실행 워크트리의 `git branch --show-current`(감지 소스도 해당 워크트리 루트 기준). **trunk** = repo default branch ∪ {`develop`, `main`, `master`}. **기본 체인** = `origin/develop → origin/main → origin/master` 원격 존재 첫 브랜치(통합 브랜치 생성 base 순서와 동일, 후보 전무 시 fail-closed).

### 감지 순서 (엄격)

**전역 선검사:** head ∈ trunk → fail-closed (자동 감지·메타 분기 전 경로, 수동 `--base` 면제 — 메인 클론 실행 시 역방향 PR 차단).

| # | 소스 | 규칙 | 실패 시 |
|:-:|------|------|--------|
| 0 | **메타 변경 분기 (선검사)** | 현재 ship 사이클의 PRD(`docs/prd/[feature]/prd.md`)가 유형 줄 `**유형:** 하네스 메타 변경` + 간소 4섹션(`## 변경 이유`·`## 영향 파일`·`## 롤백 전략`·`## 검증`) 동시 존재 시 **자동 감지 우회** + `--base main` 적용 | 식별자 부재 → 다음 소스로 진행 |
| 1 | 프로젝트 `docs/tasks.md` | 라인 시작 앵커 정규식 `^[\s\-\*|]*통합 브랜치:\s*`?([A-Za-z0-9/_\-]+)`?` 로 **정확히 1건** 매칭 | 2건 이상 → fail-closed / 0건 → 다음 소스 |
| 2 | 프로젝트 `CLAUDE.md` | 동일 정규식 정확히 1건 매칭 | 2건 이상 → fail-closed / 0건 → 다음 소스 |
| 3 | 레포 default branch | `gh repo view --json defaultBranchRef` | 결정 불가 → fail-closed |

**parent 표기:** 앵커 라인 내 `\(←\s*`?([A-Za-z0-9/_\-]+)`?\s*\)` 1건(예: `통합 브랜치: \`feat/x\` (← main)`). 라인에 `(←`·`(<-` 토큰이 있는데 정규식 불일치·2건 이상·공백 포함이면 fail-closed(ASCII `(<-` 미지원). 토큰 없으면 미표기 = 기본 체인. 기록 주체는 `rp-dev` 진입 4단계([`rp-dev.md`](rp-dev.md)).

### 앵커 해석 (소스 1·2 채택 후 분기)

| 분기 | 조건 | base 결정 |
|------|------|-----------|
| **A. 최종 통합 PR** | head = 앵커 (병렬 개발 흐름: 태스크 → 통합 로컬 머지 → 통합 → base PR) | 앵커 parent(미표기 시 기본 체인) → 아래 "parent 검증" |
| **B. 앵커 = base** | head ≠ 앵커 (예: 앵커 `main` + head `feat/x`, 레거시 태스크 → 통합 PR) | 앵커. 앵커 ∈ trunk 이면 stale 검사 생략, ∉ trunk 이면 "stale 판정"(원격 부재 시 "삭제 브랜치 판정") |

**분기 A 평가 순서:** (전역 선검사 통과 후) ① parent 파싱 ② parent = 앵커 → 즉시 fail-closed ③ parent 검증 ④ 최종 base 원격 존재 확인. 앵커(head) 자체의 원격 존재·stale 검사는 생략(PR base 결정이 push 보다 선행).

**parent 검증 (분기 A):** parent ∈ trunk → 채택. parent ∉ trunk(중첩 통합) + 원격 존재 → "stale 판정", stale 아니면 parent 채택(stacked PR). parent 원격 부재 → "삭제 브랜치 판정".

### 앵커 stale fallback

- **stale 판정 (브랜치 X ∉ trunk, 원격 존재):** `git fetch origin` 후 trunk 원소 t 중 하나에 대해 `origin/t..origin/X` **0 커밋** AND `origin/X..origin/t` **≥1 커밋** → X 는 t 에 완전 병합 = **stale**. 양방향 0 커밋(t 와 동일 tip)은 "삭제 브랜치 판정"의 merged PR 기준으로 확정, 미충족 시 X 채택
- **삭제 브랜치 판정 (X 원격 부재):** `gh pr list --head X --state all --json state,mergedAt,headRefOid` 의 **최신 PR 1건이 MERGED 이고 headRefOid 가 trunk 에 포함** → stale, 그 외 fail-closed(미머지 폐기 브랜치 커밋 혼입 차단). 수용 위험: 최신 머지 후 동일 이름 브랜치에 추가 커밋 후 삭제 — PR diff 가 [9]·CI 를 그대로 거침
- **fallback**: stale 시 X 채택을 거부하고 기본 체인을 `--base` 로 사용 + 1줄 통지
- **앵커 정리**: 같은 PR 에서 앵커 문서(`docs/tasks.md` 등) 갱신 — 분기 A 는 `(← parent)` 표기만 fallback base 로 교체(앵커 브랜치명 유지), 분기 B 는 앵커 라인을 fallback 결과로 교체. **Lite 트랙은 생략**(`docs/tasks.md` 무갱신 우선)
- **head PR 머지 상태와 독립**: 본 검증은 *base(타깃)* 측. *head* 브랜치의 기존 PR 이 MERGED/CLOSED 면 신규 PR 생성(단계 4·5, OPEN 만 재사용) — 두 축은 별개

### 케이스 판정표

| # | head | 앵커 / 상황 | 결과 base |
|:-:|------|------|-----------|
| 1 | `feat/x` | `feat/x (← main)` | `main` |
| 2 | `feat/x` | `feat/x` (parent 미표기) | 기본 체인 |
| 3 | `feat/x` | `feat/x (← feat/p)`, `feat/p` 원격 존재·미머지 | `feat/p` (stacked) |
| 3a | `feat/x` | `feat/x (← feat/p)`, `feat/p` 원격 존재·trunk 에 병합 | stale → 기본 체인 + 통지 |
| 3b | `feat/x` | `feat/x (← feat/p)`, 원격 삭제·최신 PR MERGED(SHA trunk 포함) | stale → 기본 체인 + 통지 |
| 3c | `feat/x` | `feat/x (← feat/p)`, 원격 삭제·최신 PR 미머지/0건 | fail-closed |
| 3d | `feat/x` | `feat/x (← feat/p)`, 원격 존재·trunk 와 동일 tip·merged PR 없음 | `feat/p` |
| 4 | `feat/x` | `feat/x (← feat/x)` | fail-closed (② parent = 앵커) |
| 4b | `feat/x` (미push) | `feat/x (← main)` | `main` (앵커 원격 검사 생략) |
| 5 | `feat/y` | `main` | `main` |
| 5b | `feat/y` | `main`, develop 존재·main 포함 | `main` (trunk 앵커 stale 생략) |
| 5c | `hotfix/z` (Lite) | base 잔존 `feat/x (← main)`, `feat/x` 머지·원격 삭제 | 기본 체인 + 통지 |
| 5d | `feat/T-02` (레거시) | `feat/mvp-v1`, 원격 존재·미머지 | `feat/mvp-v1` |
| 6 | `main` | `feat/x` | fail-closed (head ∈ trunk) |
| 6b | `develop` | 수동 `--base main` | `main` (오버라이드) |
| 7 | 메타 PRD 분기 | — | `main` (분기 0) |

### 수동 오버라이드

사용자가 `rp-ship --base <X>` 로 명시 전달 시 자동 감지 **비활성화**하고 `<X>` 사용. 감지 로직을 거치지 않는 유일한 우회 경로. "head ∈ trunk" 검사 면제(develop → main 릴리스 PR 경로 보존), "base = head" 검사는 유지.

### Fail-closed 조건 (ship 중단, 사용자 확인 요구)

- 감지된 브랜치·parent 값에 공백/`\n` 포함, parent 표기 형식 불일치
- 감지 정규식이 2건 이상 매칭 (모호성)
- **최종 base** 가 원격에 부재 (`git ls-remote --exit-code origin refs/heads/<base>` 실패) — 분기 A 의 앵커(head)는 검사 대상 아님
- 최종 base = head (수동 오버라이드 포함 전 경로)
- head ∈ trunk (전역 선검사 — 수동 `--base` 면제)
- 분기 A parent = 앵커, 삭제 브랜치 판정 미충족
- `HEAD` 가 detached 상태
- 프로젝트 루트를 찾지 못함 (워크트리에서 `.git`은 **파일**(gitdir 포인터)이므로 `.git` 디렉터리·파일 모두 정상 루트로 인식)
- 느슨한 브랜치명 추론(`feat/mvp-*` 등) 금지 — 반드시 `통합 브랜치:` 앵커 필드만 권위

## README 확인

커밋 후·푸시 전에 README.md 가 이번 변경과 어긋나는지 확인한다. 채점·재시도 횟수는 없다.

- 확인 대상: 이번 변경이 건드린 것만 — 디렉토리 구조, 설치·실행 명령, 기능 목록, 기술 스택
- 어긋나면 README 를 고쳐 같은 브랜치에 커밋한 뒤 푸시한다. 어긋남이 없으면 그대로 진행
- 정책: [`../harness-ship.md`](../harness-ship.md) "푸시 전 README 확인"

## CI 분기

컨플릭트 선행 가드(CI 대기 이전)는 위 "컨플릭트 선행 가드" 섹션 SSOT — `MERGEABLE` 확정 후 아래 CI 분기 진행.

```
PR 생성 시점에 .github/workflows/ 확인
  ├── CI 있음 → 가드 (a) 동기 검증: `gh pr checks <num> --watch` 종결 대기
  │             → 재호출 exit 0 + pending/queued/in_progress/fail 0건 검증
  │             → 통과 시 `gh pr merge <num> --merge --delete-branch` (auto 없이)
  │             → 미통과 시 자동 머지 중단 + 사용자 보고
  └── CI 없음 → 가드 (a) 통과로 취급 (사용자 질문·통지 없음)
                → (b)(c) 평가 후 `gh pr merge <num> --merge --delete-branch`
```

**⛔ 절대 금지 패턴:** `gh pr merge --auto` (단독·옵션 조합 무관 어떤 형태로도). GitHub `--auto` 는 branch protection 의 required status checks 통과 시 자동 머지인데, **Free plan + private repo** 또는 required check 미지정 등 인프라 결손 시 **즉시 머지로 fallback** → 가드 (a) 동기 검증 우회. 위반 사례: museum-finder PR #274 r1 / #294 / #225 / #296.

## 절대 규칙

→ **SSOT**: [`../harness-absolute-rules.md`](../harness-absolute-rules.md) — CI 통과 전 머지 금지, 자동 머지 가드 3종 AND, PR base 자동 감지(fail-closed), feat 브랜치 직행 배포 금지, rp-ship 필수 호출, 비상 탈출구 `RP_SHIP_MANUAL=1`. 본문 중복 금지.

**본 스킬 한정 보조 규칙:**
- **머지 전략**: `--merge` 고정 (squash/rebase 금지)
- **동일 브랜치 재PR**: MERGED/CLOSED된 PR이 있어도 신규 PR 생성 (OPEN PR만 재사용)
- **QA·코드리뷰·인프라리뷰 이수 확인**: PR 생성 직전 `rp-qa`·`rp-code-review`·`rp-infra-review` 완료 상태 체크. 확인 근거는 **같은 세션의 통과 출력**(`✓ [8]`·`✓ [9]`)이다. 미완 단계가 확인되면 ship 을 멈추고 해당 단계로 복귀한다. 확인 불가(세션 교체·`/rp-ship` 단독 호출·컨텍스트 요약으로 통과 출력 유실)면 ship 을 멈추고 [8] 부터 다시 수행한다 (메타 단축 경로는 `rp-qa` 메타 QA·`rp-code-review` 이수 확인). **인프라 축의 정당한 skip(콘텐츠·메타 변경·N/A 반환)은 이수로 간주**

## 머지 후 검증

- `git log [target-branch] --oneline -3`으로 커밋 반영 확인
- 배포 워크플로우 상태 확인: `gh run list --limit 1`
- 배포 완료 시 라이브 URL 안내

## 워크트리 정리 (서브 레포 한정)

PR 머지 완료 후 통합 워크트리와 잔여 태스크 임시 워크트리를 점검·제거한다. **하네스 메타 레포는 스킵.**

- **0. 선행:** `git -C "<서브레포 루트>" fetch origin` 실행(실패 시 fail-closed 제거 보류 + 사용자 알림)
- **① 잔여 태스크 임시 워크트리(`worktrees/<통합브랜치 슬래시→대시>-T-*`) 선점검:** `clean` AND `git -C "<임시워크트리>" rev-list --count <통합브랜치>..HEAD == 0`(`<통합브랜치>` 부재 시 최신 `origin/<base>..HEAD`)이면 `git -C "<서브레포 루트>" worktree remove <경로>` 실행, 미완료(`dirty` 또는 `rev-list > 0`)면 **제거 보류 + 사용자 알림**(`--force` 금지)
- **② 통합 워크트리(`worktrees/<통합브랜치 슬래시→대시>`) 점검:** `clean` AND `git -C "<통합워크트리>" rev-list --count origin/<base>..HEAD == 0`이면 `git -C "<서브레포 루트>" worktree remove <경로>` + 필요 시 `git -C "<서브레포 루트>" worktree prune`, 미완료(`dirty` 또는 `rev-list > 0`, git remove 거부)면 **제거 보류 + 사용자 알림**(`--force` 금지), 다음 `rp-dev` 진입 시 재확인
- 상세: [`../harness-dev.md` §워크트리 격리](../harness-dev.md)

## 완료 조건

- PR 머지 완료
- 배포 워크플로우 성공
- 라이브 URL 사용자에게 전달

## ▶ 자동 전환

배포 완료 즉시 `✓ [11] 배포 완료. 회고가 필요하면 /rp-retro` 출력. 회고는 사용자 명시 명령 시에만 실행 (자동 진입 없음).

→ 배포 상세: [`../harness-ship.md`](../harness-ship.md)
