# Harness: 개발 단계

## 브랜치 전략

```
origin/[base]                        ← 베이스 (develop→main→master 순 자동 감지)
  └── <통합브랜치> (예: feat/[project]) ← 통합 브랜치 (통합 워크트리에서 체크아웃)
       ├── feat/T-01-description     ← 태스크 브랜치 (순차: 통합 워크트리 / 병렬: 임시 워크트리)
       ├── feat/T-02-description
       └── ...
  ← 최종 PR (통합 → base)
```

| 규칙 | 내용 |
|------|------|
| 베이스 감지 | 유저 미지정 시 `origin/develop → origin/main → origin/master` 순 첫 존재 채택. SSOT: [`harness-absolute-rules.md`](harness-absolute-rules.md) §배포·머지·브랜치 |
| 최신화 | 통합 브랜치 생성 전 `git fetch origin`, `origin/[base]` 기준 생성 (로컬 stale 금지) |
| 통합 브랜치 | `<통합브랜치>`(예: `feat/[project-name]`), `origin/[base]`에서 생성, **통합 워크트리에서만 체크아웃** |
| 태스크 브랜치 | `feat/T-XX-description`, `<통합브랜치>` 최신 커밋에서 생성 (순차: 통합 워크트리 / 병렬: 임시 워크트리) |
| 태스크 머지 | 메인이 통합 워크트리에서 태스크 → `<통합브랜치>`로 직렬 머지 (`--no-ff`, 로컬 전용 — push·PR 없음) |
| 최종 머지 | 통합 브랜치 → base (PR, `rp-ship`). `rp-ship` 은 head = 앵커를 최종 통합 PR 로 판정해 base = 앵커 `(← <base>)` 채택 — [`skills/rp-ship.md`](skills/rp-ship.md) "PR base 자동 감지" |
| 로컬 git 예외 (SSOT) | `rp-ship` 경유 절대 규칙의 예외. 불변 조건: **push·PR·원격 갱신 없음** AND **ref 변경 명령의 HEAD ∉ trunk**(trunk = default·develop·main·master; HEAD = 통합·태스크·Lite 핫픽스 브랜치). 대상: 커밋(초기 이관·태스크·`docs/tasks.md` 갱신·원복)·`merge --no-ff`·`merge origin/[base]`/`merge <통합브랜치>` 반영·`reset --merge`·`git rm`. 원격 무영향 관리 명령(`worktree add/remove/prune`·`branch -d`(대상 ∉ trunk)·`checkout --` 원복·`info/exclude` 갱신)은 메인 클론 실행 허용, 메인 클론 커밋 금지. 원격 반영은 `rp-ship` 단독 |
| **base 직접 push** | **금지** — 반드시 PR 경유 |

## 워크트리 격리 (서브 레포 한정)

통합 브랜치(=서로 다른 기능/프로젝트)와 병렬 태스크(`Wave` 내 최대 2개)의 작업 공간을 분리해 파일 충돌·stale 머지를 방지한다. **하네스 메타 레포 적용 외.** (Lite 트랙은 통합 워크트리 단일 순차 실행을 유지하며, 병렬 `Wave`·임시 워크트리만 적용 외.)

> `<서브레포 루트>` = 하네스 루트 오픈 시 `repositories/[project]`, Antigravity 서브레포 단독 오픈 시 `.`

| 규칙 | 내용 |
|------|------|
| 격리 단위 | 통합 브랜치별 **통합 워크트리** 1개(`worktrees/<통합브랜치 슬래시→대시>/`). 병렬 `Wave`(최대 2개) 실행 시 통합 브랜치 최신 커밋에서 태스크별 **임시 워크트리**(`worktrees/<통합브랜치 슬래시→대시>-T-XX/`)를 병행 생성하고 직렬 머지·검증 통과 즉시 제거 |
| `.gitignore` 사전 확인 | 워크트리 생성 전 `git -C "<서브레포 루트>" check-ignore -q worktrees/` 확인. 미제외 시 기본 자동 경로 **(b)**: `(cd "<서브레포 루트>" && EXCLUDE=$(git rev-parse --git-path info/exclude) && mkdir -p "$(dirname "$EXCLUDE")" && (grep -qxF 'worktrees/' "$EXCLUDE" 2>/dev/null \|\| printf '\nworktrees/\n' >> "$EXCLUDE"))` 실행 후 `check-ignore -q worktrees/` 재확인 + 1줄 통지(메인 클론 clean 유지). 재확인 실패(`.gitignore` `!worktrees/` 부정 패턴 등) 또는 `.gitignore` 수정 불가 저장소는 **fail-closed 중단 + 경로 (a) `base` `.gitignore` 선행 PR 안내** |
| 메인 클론 정책 | `<서브레포 루트>/` 메인 클론은 **베이스 브랜치에 clean 유지**. 통합 브랜치는 통합 워크트리에서만 체크아웃 → 동일 브랜치 동시 체크아웃 충돌(git 제약) 회피 |
| 초기 동기화 | `[2]~[6]` 선행 단계에서 메인 클론에 생성·수정된 미커밋 워크플로우 산출물(`docs/prd/`·`docs/research/`·`docs/tasks.md`)은 통합 워크트리로 이관해 `<통합브랜치>`에 초기 커밋(신규 미추적 파일은 이동, 기존 추적 파일은 복사·커밋 확인 후 메인 클론 `git checkout --` 원복). 신규 통합 워크트리 생성 시 `git -C "<통합워크트리>" check-ignore -v worktrees/` 출력 출처가 `.gitignore`가 아니면(`info/exclude` 등) 통합 워크트리 `.gitignore`에 `worktrees/`(EOF 개행 포함)를 함께 반영해 커밋한다(이관 산출물 0건이어도 단독 초기 커밋). 그 외 무관한 미커밋 변경이 메인 클론에 남아 있으면 병렬 `Wave` 발사 전 즉시 fail-closed 중단·사용자 보고 |
| 통합 워크트리 생성 | `git -C <서브레포 루트> worktree add worktrees/<통합브랜치 슬래시→대시> -b <통합브랜치> origin/[base]` |
| 병렬 임시 워크트리 생성 | `git -C <서브레포 루트> worktree add worktrees/<통합브랜치 슬래시→대시>-T-XX -b feat/T-XX-[slug] <통합브랜치>` |
| 베이스 부재 | `origin` 리모트 없거나 develop/main/master 모두 부재 시 **중단 + 사용자 질의** (임의 로컬 fallback 금지) |
| 재진입 · 잔여 점검 | 통합 워크트리 재사용 + `git fetch` (`[base]` = 앵커 parent 표기값, 미표기 시 유저 지정 > 기본 체인 — 상세 `rp-dev` 6단계; clean이면 `git merge origin/[base]` 안내, merge 고정 — rebase·force-push 금지; 미커밋 변경 시 경고 후 사용자 선택). 잔여 `worktrees/<통합브랜치 슬래시→대시>-T-*` 점검: `clean` AND `git -C "<임시워크트리>" rev-list --count <통합브랜치>..HEAD == 0`이면 안전 제거(`worktree remove` + 빈 로컬 브랜치 `branch -d` + 필요 시 `worktree prune`; `Done` 스킵은 `docs/tasks.md` 기준 별도 판정), 미완료(`dirty` 또는 `rev-list > 0`)면 자동 제거 보류 + 사용자 선택(`이어서 진행 / 확인 후 폐기·재생성 / 중단`, 자동 `--force`/`-D` 금지 — 상세 §충돌·실패·재진입 처리) |
| 정리 | 임시 워크트리는 태스크 직렬 머지·검증 통과 즉시 `git worktree remove` (`[7]→[8]` 전환 시 잔여 `-T-*` **0개** 필수). PR 머지 후 `rp-ship`이 **선행 `fetch origin`**(실패 시 fail-closed 보류) → ① 잔여 `-T-*`(`clean` + `<통합브랜치>..HEAD == 0`, 부재 시 `origin/<base>..HEAD`) 선점검·제거 → ② 통합 워크트리(`clean` + `origin/<base>..HEAD == 0`) 제거 + `worktree prune` 순으로 정리(미완료 시 보류 + 사용자 알림, `--force` 금지) |

## 레포 초기화 체크리스트

신규 레포 생성 시 아래 설정 적용. **기존 CI/보호 설정이 있는 레포는 스킵.**

| 항목 | 내용 | 템플릿 |
|------|------|--------|
| 원격 저장소 | `origin` 과 초기 base 브랜치 확보. 없으면 사용자에게 1회 질문(주소 제공 / 신규 생성) — 자동 생성 금지 | `rp-init` |
| 브랜치 프로텍션 | `main`·`master`·`develop` 직접 push 금지, PR 필수, CI 필수 체크(체크 이름 = CI job 이름, 템플릿은 `build`). **CI 를 적용한 레포에만** 필수 체크를 건다 | `gh api` 설정 |
| PR CI | 빌드 + 테스트 자동 실행, 실패 시 머지 차단. 코드 프로젝트에 적용(콘텐츠 프로젝트 제외) | [`templates/ci-pr.yml`](templates/ci-pr.yml) |
| 시크릿 스캔 | GitHub 기본 secret scanning + push protection | 레포 Settings |
| 머지 조건 | CI 전체 통과 필수 | 브랜치 프로텍션에 포함 |

**적용 판단:**
- `.github/workflows/` 에 CI 파일이 이미 있으면 → CI 템플릿 스킵
- 브랜치 프로텍션이 이미 설정되어 있으면 → 프로텍션 스킵

**머지 후 검증 (필수):**
- `git log <통합브랜치> --oneline -3`으로 커밋 반영 확인
- 머지 충돌 시: 아래 §충돌·실패·재진입 처리 절차(`git merge --abort` + 안전 충돌 해소 경계) 적용, 의미 불확실·3회 초과 시 중단 + 사용자 보고

## 태스크 분해

- 메인 에이전트가 PRD 기능 요구사항(`F-XX`) 기반으로 자동 분해 (`rp-workflow`·`rp-amend` Full 트랙 적용)
- 태스크 목록 파일: `<서브레포 루트>/docs/tasks.md` — 상단에 **`통합 브랜치:` 앵커 헤더**(`rp-ship` PR base fail-closed 감지 키) 보존 필수. 형식 `통합 브랜치: \`<통합브랜치>\` (← <base>)` — `rp-task` 는 브랜치명만 기록, `(← <base>)` 는 `rp-dev` 진입 4단계(신규 생성)에서 실제 사용한 `origin/[base]` 로 기록(재진입 시 표기값을 `[base]` 로 채택)

| 항목 | 내용 |
|------|------|
| ID | `T-01`, `T-02`... |
| 설명 | 구현 내용 |
| 매핑 F-XX | 대응 PRD 기능 요구사항 ID (전 F-XX 누락 금지) |
| 상태 | `Todo` / `In Progress` / `Done` (**메인 전용 갱신**) |
| 브랜치 | `feat/T-01-[description]` |
| 의존성 | 선행 태스크 ID (없으면 `—`) |
| 소유 경로 | 수정 허용 경로 목록 — **구현 경로 + 대응 테스트 파일 경로** 함께 명시 |
| Wave | 실행 순서 그룹 (`W1`, `W2a`, `W2b`...; 동일 배치 최대 2개) |

### 연관관계 분석 · 병렬 `Wave` 편성 기준 (SSOT)

1. **기능·계약 의존성 & 순환 해소:** API 계약·타입·DB 스키마·공통 유틸·컴포넌트 인터페이스 의존성을 식별한다. 순환 의존성(`T-A ↔ T-B`)이 있으면 공통 계약을 선행 단독 `Wave`로 추출하거나 단일 순차 태스크로 통합한다(순환 상태로 완료 금지).
2. **선행 공용 기반 분리:** 공용 스키마·타입·인터페이스·보일러플레이트는 앞선 단독 `Wave`로 분리해 후속 독립 기능의 병렬화 여지를 확보한다. **병렬화를 위한 억지 과분할은 금지**한다.
3. **`소유 경로` 정규화·비교:** `<서브레포 루트>` 기준 상대경로로 적고 선행 `./`·후행`/`·중복`/` 제거, 임의 glob 금지(파일·디렉터리 경로만 기재). 겹침 판정은 **디렉터리 세그먼트 단위 포함 비교**(`src/auth` ≠ `src/auth-admin`, `src/api` ⊃ `src/api/auth.ts`). 호출처·재사용 모듈 수정이 필요한 변경 영향 범위 테스트는 의존성/공용 접촉으로 분류한다.
4. **공용 파일 체크리스트 (단독 `Wave` 격리):** 아래 경로를 수정하는 태스크는 반드시 **단독 `Wave`(순차)**로 배치한다.
   - 의존성 매니저·lockfile (`package.json`, `package-lock.json`, `build.gradle*`, `pyproject.toml`, `go.mod` 등)
   - 루트 설정·빌드 설정 / DB 마이그레이션·공용 스키마 / 라우터·DI·엔트리포인트·barrel(`index.*`) / 공용 타입·상수
   - 공용 테스트 설정·픽스처·스냅샷(`conftest.py`, `tests/setup.*` 등) / 공용 문서(`docs/tasks.md`·`README.md`·API 스펙) / 공용 i18n·리소스
5. **병렬 허용 4조건 AND · 배치 분할:** (1) 선후 의존성 없음 (2) `소유 경로` 세그먼트 단위 무겹침 (3) 공용 파일 미접촉 (4) 연관관계·수정 범위 명확(불명확·레거시 `docs/tasks.md`의 `소유 경로`/`Wave` 결측 시 **fail-closed 순차**). 동일 `Wave` 내 독립 태스크가 3개 이상이면 **최대 2개씩** 하위 배치(`W2a`, `W2b`)로 분할한다.
6. **프로젝트별 비활성 탈출구:** `<서브레포 루트>/CLAUDE.md`에 **`병렬 개발: 비활성`** 선언 시 전 태스크를 통합 워크트리에서 순차 실행한다(단일 포트 서버·공유 DB·콜드 빌드 과다 프로젝트 권장).

## 스펙 변경 시 플로우

기능 추가/변경/삭제 요청 시: 질문으로 구체화 → PRD 업데이트 → 기획리뷰 ∥ 엔지니어링리뷰(병렬) → 코드 작업

**원칙:** 코드보다 문서가 먼저. 문서 없이 코드 수정 금지.
**리뷰 범위:** 전체 PRD가 아닌 변경된 부분에 한해서 수행.

## 태스크별 개발 사이클

**런타임별 개발 서브에이전트 (Dev Agent) 매핑:**

| 모드 | 호출 수단 | 병렬 실행 (최대 2개) |
|------|----------|---------------------|
| Claude-Lead | Agent 툴 (`subagent_type=general-purpose`) | 동일 메시지 2인 동시 발사 |
| Codex-Lead | `spawn_agent` | 2인 동시 발사 (불가 환경 시 순차 fallback 허용) |
| Antigravity-Lead | `invoke_subagent` (`TypeName: "self"`, `Workspace: "inherit"` + 명시적 워크트리 절대경로, `swarm` 금지) | 동일 턴 2인 동시 발사 후 비동기 fan-in (불가 환경 시 순차 fallback 허용) |

- 동시 발사 불가 환경의 순차 fallback 시 판정·검증 조건은 동일하며 **병렬 여부는 통과 조건 아님**.
- 실패·충돌 재투입도 3런타임 공통으로 **새 서브에이전트 호출**(워크트리 절대경로 + 실패 로그/충돌 내역 전달).
- **`docs/tasks.md` clean 불변식:** `docs/tasks.md`는 메인 전용(개발 서브에이전트 수정 금지). 메인이 통합 워크트리에서 상태(`In Progress`/`Done`)·재분류·소유 경로를 갱신할 때마다 `<통합브랜치>`에 즉시 커밋(`git add docs/tasks.md && git commit`)해 clean 상태를 유지한다.

### 순차 `Wave` (1개 태스크 · Lite 트랙)

- **Full 트랙 순차 태스크:** 통합 워크트리에서 태스크 브랜치 생성(단, 재진입 상태 ② 기존 임시 워크트리 직접 재사용·상태 ③ 기존 브랜치 `checkout` 시 별도 브랜치 생성 생략) → 개발 서브에이전트 1인 위임 → 빌드+테스트 직접 실행 검증 → 유닛 테스트 작성+실행 → `<통합브랜치>` 머지(`--no-ff`)+`git log` 검증 → 임시 워크트리 재사용 시 즉시 `worktree remove` → 메인이 `docs/tasks.md`(해당 태스크 등록 시) `Done` 갱신·즉시 커밋. 실패 시 재투입(최대 3회).
- **Lite 트랙:** 통합 워크트리에서 단일 핫픽스 브랜치(별도 `T-XX` 서브브랜치·임시 워크트리 없음)로 직접 구현·검증한다. 기존 프로젝트에 과거 `docs/tasks.md`가 존재해도 참조·갱신하지 않는다.

### 병렬 `Wave` (비충돌 최대 2개 태스크)

1. **임시 워크트리 생성:** `<통합브랜치>` 최신 커밋에서 최대 2개 생성 (`worktrees/<통합브랜치 슬래시→대시>-T-XX`, `feat/T-XX-[slug]`). 앞 배치 직렬 머지·검증·워크트리 제거 완료 후 다음 배치(`W2b`)를 생성한다.
2. **환경 준비(필요 시):** gitignored 의존성·로컬 `.env`가 필요하면 lockfile 무변경 명령(`npm ci`, `uv sync --frozen` 등) 또는 로컬 `.env` 준비(단 `.env` 커밋·스테이징 금지, 임시 워크트리 제거 전 로컬 시크릿 정리). 설치·콜드 빌드 비용이 구현 시간을 초과하면 프로젝트 `CLAUDE.md`에 `병렬 개발: 비활성` 권장.
3. **최대 2인 동시 발사:** 각 개발 서브에이전트에 1태스크·워크트리 절대경로·허용 `소유 경로`를 전달하고, **`소유 경로` 외·`docs/tasks.md` 수정 금지** 및 **통합 브랜치 직접 조작 금지**를 명시한다. 유닛 테스트는 mock/standalone·동적 포트·격리 임시경로 전제.
4. **각자 구현·커밋:** 각 개발 서브에이전트는 자기 워크트리에서 구현·유닛 테스트 작성 및 실행·태스크 브랜치 커밋 완료 후 결과 반환.
5. **메인 직렬 머지·검증 (태스크 ID 순, 1개씩):**
   - (a) **4단계 머지 전 검사:** ① 메인 클론·통합 워크트리 `git status --porcelain` clean ② 태스크 워크트리 clean + `git rev-list --count <통합브랜치>..<태스크브랜치> >= 1` ③ `git diff --no-renames --name-only <통합브랜치>...<태스크브랜치>`(3-dot `merge-base` 기준이라 통합 브랜치의 `docs/tasks.md` 메타 커밋 미유입) ④ 소유 경로 외·`docs/tasks.md` 변경 0건 확인
   - (b) 통합 워크트리에서 `PRE_MERGE_SHA=$(git rev-parse HEAD)` 기록 후 `git merge --no-ff feat/T-XX-[slug]`
   - (c) **메인이 직접 빌드 + 전체 테스트 실행 검증** (에이전트 보고만 신뢰 금지)
   - (d) `git log <통합브랜치> --oneline -3` 커밋 반영 확인
   - (e) 통과 시 임시 워크트리 제거(`git -C <서브레포 루트> worktree remove worktrees/<통합브랜치 슬래시→대시>-T-XX`) + **통합 워크트리**(`HEAD`=`<통합브랜치>`)에서 선택적 `git branch -d feat/T-XX-[slug]`(`-D` 금지) 및 `docs/tasks.md` `Done` 갱신·즉시 커밋

### 충돌·실패·재진입 처리

| 상황 | 처리 |
|------|------|
| `소유 경로` 외 수정·rename·미커밋·교차 오염 | 자동 머지 차단. (a) 무관 변경(Surgical 위반)은 `BASE_SHA=$(git merge-base <통합브랜치> <태스크브랜치>)` 기준으로 기존 추적 파일 `git checkout "$BASE_SHA" -- <위반파일>`, **신규 커밋 위반 파일 `git rm <위반파일>`**, 미추적 위반 파일 삭제 후 안전 원복 커밋(`reset --hard` 금지) → 새 서브에이전트 재투입(3회 한도 공유). (b) 불가피한 공용 파일 수정이면 통합 워크트리에서 `docs/tasks.md` 소유 경로·`Wave`를 순차로 갱신·**즉시 커밋** 후 해당 태스크를 직렬 머지·검증(재분류 자체는 한도 미소비, 이후 실패부터 귀속) → 잔여 태스크 워크트리가 있으면 `git merge <통합브랜치>` 반영해 재검증 |
| 통합 빌드·테스트 실패 (`5(c)`, 1·2번째 공통) | `(1) HEAD != PRE_MERGE_SHA`, `(2) origin/<통합브랜치> 미존재 또는 ! git merge-base --is-ancestor HEAD origin/<통합브랜치>(원격 미푸시)`, `(3) 테스트 잔여물 정리 완료` 3조건 AND 확인 후 `git reset --merge "$PRE_MERGE_SHA"` 원복(**미충족 시 `git reset --hard` 금지 + fail-closed 중단·사용자 보고**). **1번째 실패 시:** 원복 후 2번째 태스크를 먼저 직렬 머지·검증해 통과분을 확보하고, 1번째 워크트리에 `git merge <통합브랜치>` 반영 후 새 서브에이전트 재투입(최대 3회). **2번째 실패 시:** 1번째 머지 유지 + 2번째 워크트리에 `git merge <통합브랜치>` 반영 후 새 서브에이전트 재투입(최대 3회, 초과 시 중단 + 사용자 보고) |
| 2번째 머지 시 예상 외 파일 충돌 | 통합 워크트리 `git merge --abort` → 소유 경로 누락/공용 파일 기인이면 먼저 통합 워크트리에서 `docs/tasks.md` 소유 경로 갱신·**즉시 커밋** → 새 서브에이전트가 2번째 워크트리에서 `git merge <통합브랜치>` 실행·안전 충돌만 해소(의미 불확실 시 즉시 `git merge --abort` + 중단 보고, rebase 금지, 3회 한도 공유) |
| 병렬 유닛 테스트 포트·락 경합 | 3회 재시도 소진 없이 즉시 해당 `Wave`를 **순차 fallback** 전환 + 프로젝트 `CLAUDE.md`에 `병렬 개발: 비활성` 권고 출력 |
| 한쪽 서브에이전트 기술 실패 | 정상 태스크 보존, 실패 태스크만 새 서브에이전트로 재발사(추가 최대 2회 = 총 3회, 지속 시 중단 + 사용자 보고) |
| 부분 완료 `Wave` 재진입 · `/rp-dev T-XX` · 잔여 `-T-*`/브랜치 (4상태 배타 분리) | **정리 안전성**(`clean && git -C "<임시워크트리>" rev-list --count <통합브랜치>..HEAD == 0`, `<통합브랜치>` 부재 시 `origin/<base>` fallback)과 **`Done` 스킵**(`docs/tasks.md` 상태 `Done` 또는 `<통합브랜치>` 머지 커밋 확인)을 분리 판정한다. ① **임시 워크트리 존재 + `clean` + `rev-list == 0`:** 안전 제거(`worktree remove` + 통합 워크트리에서 `branch -d` + `worktree prune`). `Done`이면 스킵, `Todo`/`In Progress`(커밋 전 중단)면 정상 실행(스킵 금지). ② **임시 워크트리 존재 + 미완료(`dirty` 또는 `rev-list > 0`):** 자동 제거 보류 + 사용자 선택(`이어서 진행 / 확인 후 폐기·재생성 / 중단`). 이어서 진행은 `worktree add`·통합 체크아웃 없이 **기존 임시 워크트리를 직접 재사용**하고 단독 재개여도 머지·검증 직후 `worktree remove` 필수. 폐기·재생성 시 사용자 명시 확인 후에만 해당 `-T-XX` 한정 `worktree remove --force` + `branch -D` 실행(자동 금지). ③ **임시 워크트리 없음 + 미머지 로컬 브랜치 존재(`rev-list > 0`):** 덮어쓰기·자동 `-D` 금지 + 동일 3선택지. 단일 순차 재개는 통합 워크트리 `git checkout feat/T-XX-[slug]`, 병렬 복귀는 `worktree add <경로> <브랜치>` 후 머지 직후 `worktree remove`. ④ **임시 워크트리 없음 + 0커밋 빈 로컬 브랜치(`Todo`/`In Progress`):** 통합 워크트리 `git branch -d feat/T-XX-[slug]` 정리 후 정상 실행 |

**⛔ 절대 규칙 (위반 시 즉시 중단):**
- **에이전트당 1태스크만 위임** (여러 태스크 한번에 금지)
- **동시 실행 개발 서브에이전트 최대 2개** (비충돌 `Wave` 한정; `소유 경로` 외·`docs/tasks.md` 수정 및 통합 브랜치 직접 조작 금지)
- 에이전트 완료 후 **메인이 빌드 + 전체 테스트 직접 실행하여 검증** (에이전트 보고만 믿지 않음)
- 테스트 코드 없이 커밋/머지 금지
- 테스트·빌드 미통과 상태에서 다음 `Wave`/태스크 진행 금지
- `[7]→[8]` 전환 전 해당 통합 브랜치의 잔여 임시 워크트리(`worktrees/<통합브랜치 슬래시→대시>-T-*`) **0개** 필수(미완료(dirty·미머지) 워크트리 잔존 시 QA 진입 차단 + 사용자 보고)
- 이 규칙은 "급해서", "간단해서", "나중에" 등 어떤 이유로도 예외 불가

**테스트 규칙:**
- 비즈니스 로직·DB 접근 중심으로 작성 (trivial 코드 제외)
- 프론트엔드는 빌드 통과 + 컴포넌트 렌더링 테스트 필수
- 테스트 실패 시 새 개발 서브에이전트 자동 수정 (최대 3회)
- 테스트 미통과 상태로 커밋·푸시하지 않는다 — 메인이 테스트·빌드를 직접 실행해 확인하고, PR 에서는 CI 가 차단한다
- **변경 영향 범위 회귀 테스트 필수** — 변경으로 영향받는 기존 동작(호출처·재사용 모듈·인접 분기)에 회귀 테스트를 추가한다. 누락 시 [9] 감점 ([`harness-code-review.md`](harness-code-review.md) "특수 규칙")

**각 태스크 완료 시 필수 체크:**
- [ ] 소유 경로 외·`docs/tasks.md` 무단 변경 0건 (병렬 `Wave`)
- [ ] 테스트 코드 작성됨
- [ ] 메인이 직접 테스트 전체 통과·빌드 성공 확인
- [ ] 통합 브랜치 직렬 머지(태스크 브랜치 사용 시) + `git log` 검증 + 임시 워크트리 제거(임시 워크트리 사용 시) + `docs/tasks.md` 갱신 커밋(Full 트랙 등록 시)

**자동 진행 원칙:**
- 검증 통과 시 사용자에게 묻지 않고 다음 `Wave`/태스크 자동 진행
- 검증 실패·충돌 한도 초과·미완료(dirty·미머지) 워크트리 잔존 시에만 멈추고 보고
- 전체 태스크 완료 + 잔여 임시 워크트리 0개 확인 후 QA 단계로 자동 전환

## 코드 작성 참고 (중복·구조)

> 참고 가이드 — 이 절 자체는 리뷰 감점·차단 근거가 아니다.

| 구분 | 내용 |
|------|------|
| 추출 고려 | 이번 변경 범위에서 **같은 로직이 2회 이상 반복**되면 메서드·유틸·클래스로 추출해 중복을 제거한다 |
| 피할 것 | 다른 동작을 **플래그·파라미터 추가로 한 메서드에 합치기** · 한 클래스에 책임 몰아넣기 · 사용처 1곳뿐인 선제 일반화 |
| 범위 | 이번 변경이 건드리는 코드 안의 중복만. 무관한 기존 코드 리팩터는 CLAUDE.md Surgical 원칙 적용 |

## 다음 단계

개발 완료 후 자동 전환:

| 단계 | 상세 문서 |
|------|----------|
| QA + 콘텐츠 검수 | [`harness-qa.md`](harness-qa.md) |
| 코드 리뷰 (7항목) | [`harness-code-review.md`](harness-code-review.md) |
| 인프라 리뷰 (코드 리뷰와 병렬) | [`harness-infra-review.md`](harness-infra-review.md) |
| 산출물 보고 + 배포 | [`harness-ship.md`](harness-ship.md) |
| README 규칙 | [`harness-readme.md`](harness-readme.md) |
