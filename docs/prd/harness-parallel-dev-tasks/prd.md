# PRD: 비충돌 태스크 최대 2병렬 개발 + 연관관계 기반 태스크 분해

**상태:** Approved ([4] 9.00 · [5] 8.60 · [9-코드] 8.86)
**유형:** 하네스 메타 변경

---

## 변경 이유

| # | 문제 | 근거 |
|:-:|------|------|
| 1 | 독립 태스크도 단일 워크트리에서 1개씩 순차 실행돼 [7] 개발 리드타임이 태스크 수에 비례해 증가한다 | [`docs/harness-dev.md`](../../harness-dev.md) 30·76~86행, [`docs/skills/rp-dev.md`](../../skills/rp-dev.md) 27~41행 — 통합 브랜치 1개당 워크트리 1개, 전 태스크 순차 진행 고정 |
| 2 | `[6] rp-task`가 `의존성`만 기록하고 예상 수정 경로(`소유 경로`)·공용 파일 접촉 여부·선행 계약 분리를 다루지 않아 충돌 가능성을 사전에 판별할 수 없다 | [`docs/skills/rp-task.md`](../../skills/rp-task.md) 22~31행 — 파일 범위·실행 그룹(`Wave`) 기준 부재 |
| 3 | 개발 서브에이전트의 런타임별 호출 주체(Claude · Codex · Antigravity)와 병렬 시 워크트리 격리·경계 검사·직렬 머지 규칙이 미정의 상태다 | 리뷰([4]·[5]·[9])는 3런타임 병렬·fallback 계약을 갖췄으나 [7] 개발은 "Dev Agent에 1태스크 위임"만 명시 |

**사용자 가치:** 코드 충돌이 없는 독립 태스크를 최대 2개까지 동시 구현해 개발 속도를 높이고, 태스크 분해 시 연관관계·선행 계약·소유 경로를 먼저 잠가 병렬·순차 모두에서 결합과 머지 충돌을 줄인다.

## 결정 사항

| # | 항목 | 결정 | 기각 대안 (A/B/C/D) | 근거 유형 |
|:-:|------|------|----------------------|-----------|
| 1 | 동시 실행 상한 | **(A) 사용자 결정:** 비충돌 `Wave` 내 **최대 2개** 개발 서브에이전트 동시 실행 | (B) 1개 순차 유지(속도 개선 불가) / (C) 3~4개 이상 병렬(머지 충돌·빌드 자원 경합 급증) / (D) 무제한 병렬(리소스 고갈·디버깅 불가) | 사용자 결정 |
| 2 | 프로젝트별 비활성 탈출구 | **(A) 가정:** 리소스 경합·콜드 빌드 과다 프로젝트는 `<서브레포 루트>/CLAUDE.md`에 단일 키 **`병렬 개발: 비활성`** 선언 시 전 태스크 순차 실행 (`Dev Agent` 미포함 키로 `scripts/sync-skills.py` 치환 변조 원천 차단) | (B) 탈출구 없음(공유 DB·단일 포트 프로젝트 flaky 테스트 대응 불가) / (C) `최대 Dev Agent: 1` 이중 키 허용(`sync-skills.py`의 `Dev Agent→개발자` 치환과 충돌·표기 불일치) / (D) 환경변수 전용(프로젝트 영구 설정 관리 어려움) | 엔지니어 판단 |
| 3 | 작업 공간 격리 방식 | **(A) 가정:** 병렬 태스크마다 서브레포 내부 임시 워크트리(`worktrees/<통합브랜치 슬래시→대시>-T-XX/`)를 `git -C <서브레포 루트> worktree add`로 생성. 3런타임 공통 계약 유지(Antigravity는 `Workspace: "inherit"` + 명시적 경로) | (B) 단일 워크트리 공유(동시 `git checkout`·커밋·빌드 충돌) / (C) 런타임별 자체 workspace 분기(Antigravity `share`/`branch`는 하네스 루트 복제라 `.gitignore` 제외된 `repositories/[project]/` 미포함) / (D) 별도 `git clone`(디스크·의존성 중복 과다) | 엔지니어 판단 |
| 4 | 연관관계·충돌 불가 판정 | **(A) 사용자 결정 + 가정:** `[6] rp-task`에서 태스크 간 연관관계(사용자 지시)를 분석해 `의존성` + `소유 경로`(구현+대응 테스트 경로) + 공용 파일 체크리스트 + 선행 계약 단독 `Wave` 분리를 수행(`가정:`). 경로 겹침·공용 파일 접촉·판단 불명확 시 **fail-closed 자동 순차** | (B) 실행 후 git 충돌 시만 대응(재작업 비용 과다) / (C) 에이전트 즉흥 판단(기준 불일치·충돌 빈발) / (D) 파일 락 스크립트 도입(복잡도 과잉·문서 메타 변경 범위 초과) | 사용자 결정 + 엔지니어 판단 |
| 5 | 머지·경계 검사·검증 책임 | **(A) 가정:** 개발 서브에이전트는 자기 태스크 워크트리에서 구현·유닛 테스트·커밋만 수행(`docs/tasks.md` 수정 금지). **메인이 통합 워크트리에서 태스크 ID 순으로 1개씩 `소유 경로 diff 검사(--no-renames)` → `직렬 머지(--no-ff)` → `직접 빌드·전체 테스트 검증` → `임시 워크트리 제거` → `docs/tasks.md` 상태 갱신·즉시 커밋** (clean 불변식 유지) | (B) 개발 서브에이전트가 통합 브랜치 직접 머지(동시 머지 레이스·셀프 보고 신뢰 위험) / (C) 2개 동시 머지 후 1회 검증(원인 태스크 특정 불가) / (D) 머지 후 소유 경로 검사 또는 `docs/tasks.md` 미커밋 갱신(통합 브랜치 오염·후속 검사 ① 자가 차단) | 엔지니어 판단 |
| 6 | 충돌·통합 실패 원복 방식 | **(A) 가정:** 1·2번째 태스크 공통으로 머지 직전 `PRE_MERGE_SHA`를 기록하고, 충돌 시 `git merge --abort` · 통합 검증 실패 시 `PRE_MERGE_SHA` 3조건(미푸시 포함) 충족 하에 `git reset --merge "$PRE_MERGE_SHA"`로 통합 브랜치 정상 상태 복구(미충족 시 fail-closed 중단·보고) → 새 개발 서브에이전트가 실패 태스크 워크트리에서 `git merge <통합브랜치>` 반영 후 수정·재검증(최대 3회 한도 공유, rebase·force-push 금지) | (B) `HEAD~1` 하드코딩 reset(0커밋/no-op 시 직전 통과 태스크 유실) / (C) `git rebase` 강제(기존 merge 고정 정책과 모순) / (D) 통과 태스크까지 전체 롤백(불필요한 폐기) | 엔지니어 판단 |

## 스코프 · 경계 · 예외 분기

- **In-Scope:**
  - 적용 흐름: `rp-workflow` · `rp-amend` **Full 트랙**의 서브레포 개발 (`<서브레포 루트>` = 하네스 루트 오픈 시 `repositories/[project]`, Antigravity 서브레포 단독 오픈 시 `.`)
  - `[6] rp-task` 연관관계 분석(기능·계약 의존성, 공용 계약 선행 단독 `Wave` 추출, 순환 의존성 해소, `소유 경로`, 공용 파일 체크리스트, `Wave` 최대 2개 배치, `통합 브랜치:` 앵커·`매핑 F-XX` 보존)
  - `[7] rp-dev` 비충돌 태스크 최대 2병렬 실행(임시 워크트리 격리·`.gitignore` 사전 확인·부트스트랩·런타임별 개발 서브에이전트 호출·4단계 머지 전 검사·직렬 머지·`PRE_MERGE_SHA` 안전 원복·완료 시 잔여 임시 워크트리 0개 게이트·순차 fallback)
  - `[11] rp-ship` 머지 후 워크트리 정리 시 잔여 태스크 임시 워크트리(`worktrees/<통합브랜치 슬래시→대시>-T-*`) 점검·정리
  - 3런타임 어댑터(`CLAUDE.md`·`AGENTS.md`·`GEMINI.md`), `docs/harness-workflow.md`, `README.md`, 3런타임 스킬 동기화(`.codex/skills/`·`.agents/skills/`)
- **Out-of-Scope:**
  - 3개 이상 병렬 실행, 자동 스케줄링/파일 락 스크립트 신규 개발, `scripts/` Python 코드 변경, 하네스 메타 변경 단축 경로 및 `rp-amend` Lite 트랙(단일 태스크), 기존 로컬 미커밋 파일(`.claude/settings.json`) 수정
- **예외·실패 모드 분기:**

| 시나리오 | 감지 | 대응 |
|---------|------|------|
| `소유 경로` 겹침·상하위 포함 | `[6] rp-task` 경로 정규화(상대경로, `./`·후행`/`·중복`/` 제거, 임의 glob 금지) 후 **디렉터리 세그먼트 단위 비교**(`src/auth` ≠ `src/auth-admin`, `src/api` ⊃ `src/api/auth.ts`) | 동일 `Wave` 금지 → 선후 순차 `Wave` 배치 |
| 공용 파일 접촉(의존성 매니저/lockfile, 루트 설정, DB 마이그레이션/공용 스키마, 라우터/DI/엔트리포인트/barrel `index.*`, 공용 타입/상수, 공용 테스트 설정·픽스처/스냅샷 `conftest.py`·`tests/setup.*`, 공용 문서 `docs/tasks.md`·`README.md`·API 스펙, 공용 i18n/리소스) | `[6] rp-task` 체크리스트 대조 | **단독 `Wave`(순차 실행)** 격리 |
| 연관관계·수정 범위 불명확 또는 레거시 `docs/tasks.md`(`소유 경로`·`Wave` 부재/빈 값) | `[6] rp-task` / `[7] rp-dev` 파싱 시 결측 | **fail-closed 전 태스크 순차 실행** |
| 순환 의존성(`T-A ↔ T-B`) 발견 | `[6] rp-task` 의존성 그래프 검사 | 공통 계약을 선행 단독 `Wave`로 추출하거나 단일 순차 태스크로 통합 (순환 상태로 분해 완료 금지) |
| 동일 `Wave` 내 독립 태스크 3개 이상 | `[6] rp-task` / `[7] rp-dev` 배치 분할 | 최대 2개 배치(`W2a`, `W2b` 등)로 분할. 앞 배치 직렬 머지·검증·워크트리 제거 완료 후 다음 배치 생성 |
| 서브레포 `.gitignore`에 `worktrees/` 미등록 | 워크트리 생성 전 `git -C <서브레포 루트> check-ignore -q worktrees/` 실패 | 워크트리 생성 차단 → 경고 후 서브레포 `.gitignore`에 `worktrees/` 추가 유도 |
| 부분 완료 `Wave` 재진입·단일 태스크 지정(`/rp-dev T-XX`)·기존 로컬 태스크 브랜치 존재 | `docs/tasks.md` 상태 확인 및 `git show-ref --verify refs/heads/feat/T-XX-[slug]` | `Done` 스킵 + 단독 잔여/지정 태스크 순차 실행. 기존 미머지 태스크 브랜치·dirty 임시 워크트리는 덮어쓰기·`-D` 금지 → 사용자 선택(기존 브랜치 이어서 진행 `worktree add <경로> <브랜치>` vs 확인 후 폐기·재생성) |
| 개발 서브에이전트가 `소유 경로` 외 파일 수정·rename·미커밋·교차 오염 | 머지 전 4단계 검사(① 메인 클론·통합 워크트리 clean ② 태스크 워크트리 clean + 커밋 ≥1 ③ `git diff --no-renames --name-only <통합브랜치>...<태스크브랜치>` ④ 소유 경로 대조) | 자동 머지 차단. (a) 무관 변경(Surgical 위반)은 `BASE_SHA=$(git merge-base <통합브랜치> <태스크브랜치>)` 기준으로 기존 추적 파일 수정·삭제는 `git checkout "$BASE_SHA" -- <위반파일>`, **신규 추가 커밋 위반 파일은 `git rm <위반파일>`**, 미추적 위반 파일은 삭제 후 안전 원복 커밋(`reset --hard` 금지) → 새 개발 서브에이전트 재투입(3회 한도 공유). (b) 불가피한 공용 파일 수정이면 통합 워크트리에서 `docs/tasks.md` 소유 경로·`Wave`를 순차로 갱신·**즉시 커밋**(clean 복원) 후 해당 태스크를 직렬 머지·검증(재분류 자체는 3회 한도 미소비, 이후 실패부터 귀속) → 잔여 태스크 워크트리가 있으면 최신 `<통합브랜치>`를 `git merge` 반영해 재검증(충돌·실패 시 새 개발 서브에이전트 재투입) |
| 2개 중 1개 통과 · 1개 실패(테스트/빌드) | 메인 직렬 검증 실패 | **1번째 실패 시:** 아래 `PRE_MERGE_SHA` 안전 원복으로 통합 브랜치를 복구한 뒤 **2번째 태스크를 먼저 직렬 머지·검증**해 통과분을 확보하고, 실패한 1번째 태스크 워크트리에 최신 `<통합브랜치>`를 `git merge` 반영해 새 개발 서브에이전트 재투입(최대 3회). **2번째 실패 시:** 1번째 머지 유지 + 2번째 태스크 워크트리에 최신 `<통합브랜치>`를 `git merge` 반영해 새 개발 서브에이전트 재투입(최대 3회, 초과 시 중단 + 사용자 보고) |
| 2번째 태스크 머지 시 예상 외 파일 충돌 | 통합 워크트리 `git merge --no-ff` 충돌 종료 | `git merge --abort` → 소유 경로 누락/공용 파일 기인이면 먼저 통합 워크트리에서 `docs/tasks.md` 소유 경로를 갱신·**즉시 커밋**(재차단·clean 실패 방지) → **새 개발 서브에이전트**가 2번째 태스크 워크트리에서 `git merge <통합브랜치>` 실행·안전 충돌만 해소(의미 불확실 시 즉시 `git merge --abort` + 중단 보고, rebase 금지, 3회 한도 공유) |
| 통합 빌드/테스트 실패 (1·2번째 태스크 공통 `5(c)`) | 메인 직렬 빌드·테스트 실패 | `(1) HEAD != PRE_MERGE_SHA`, `(2) origin/<통합브랜치> 미존재 또는 origin/<통합브랜치>가 HEAD 미포함(! git merge-base --is-ancestor HEAD origin/<통합브랜치>, 원격 미푸시)`, `(3) 통합 워크트리 테스트 잔여물 정리 완료` 3조건 AND 확인 후 `git reset --merge "$PRE_MERGE_SHA"`로 통합 브랜치 원복(**미충족 시 `git reset --hard` 금지 + 원복 중단·사용자 보고(fail-closed)**) → 위 부분 실패 순서에 따라 새 개발 서브에이전트가 실패 태스크 워크트리에서 `git merge <통합브랜치>` 반영 후 수정·재검증(3회 한도 공유) |
| 병렬 유닛 테스트 중 포트 점유·DB/파일 락 경합 | 테스트 로그에서 포트/락 경합 감지 | 3회 재시도 소진 없이 즉시 해당 `Wave`를 **순차 fallback** 전환 + 프로젝트 `CLAUDE.md`에 `병렬 개발: 비활성` 권고 출력 |
| 한쪽 개발 서브에이전트 기술 실패(도구 오류·타임아웃) | 서브에이전트 비정상 종료 | 정상 태스크 보존, 실패 태스크만 새 서브에이전트로 재발사(추가 최대 2회 = 총 3회, 지속 시 중단 + 사용자 보고) |
| 런타임 동시 발사 불가 환경(Codex · Antigravity 일부 환경) | 동시 호출 미지원 | **순차 fallback 허용** — 판정·검증 조건 동일, 병렬 여부는 통과 조건 아님 |
| 잔여 임시 워크트리 존재(`[7]` 완료·`rp-dev` 재진입·`rp-ship` 정리) | `git -C <서브레포 루트> worktree list`에서 `worktrees/<통합브랜치 슬래시→대시>-T-*` 탐색 | clean이면 제거 + 필요 시 `git worktree prune`; dirty(미커밋/미푸시)면 **제거 보류 + `[7]→[8]` QA 진입 차단 + 사용자 보고**(`--force` 금지) |
| 공유 자원·콜드 빌드 과다 프로젝트 | `<서브레포 루트>/CLAUDE.md`에 `병렬 개발: 비활성` 선언 | 전 태스크 순차 실행(단일 통합 워크트리) |

## 변경 사양

### 1. `[6] rp-task` 연관관계 분석 · `Wave` 편성 (SSOT: `docs/harness-dev.md`)

- `docs/tasks.md` 필수 요소: 상단 **`통합 브랜치:` 앵커 헤더**(`rp-ship` fail-closed 감지 키 보존) + 테이블 컬럼 `ID` · `설명` · `매핑 F-XX` · `상태` · `브랜치` · `의존성` · `소유 경로` · `Wave`
- **연관관계 분석 순서:**
  1. 기능·계약 의존성(API 계약·타입·DB 스키마·공통 유틸·컴포넌트 인터페이스) 분석 및 순환 의존성(`A↔B`) 제거
  2. 공용 계약·스키마·보일러플레이트는 **앞선 단독 `Wave`(선행 기반 태스크)**로 의도적 분리해 후속 독립 기능의 병렬화 여지 확보 — 단, **병렬화를 위한 억지 과분할 금지**
  3. 각 태스크의 `소유 경로`에 **구현 경로 + 대응 테스트 파일 경로**를 함께 명시(호출처·재사용 모듈 수정이 수반되는 변경 영향 범위 테스트는 의존성/공용 접촉으로 분류)
  4. 공용 파일 체크리스트 대조 → 해당 태스크는 단독 `Wave` 격리
  5. `Wave` 편성: 병렬 허용 4조건 AND(선후 의존성 없음 · `소유 경로` 세그먼트 단위 무겹침 · 공용 파일 미접촉 · 수정 범위 명확) 충족 시 동일 `Wave` 최대 2개 배치(3개 이상은 `W2a`/`W2b` 2개씩 분할)

### 2. `[7] rp-dev` 비충돌 최대 2병렬 개발 (SSOT: `docs/harness-dev.md`)

- **사전 확인 · 초기 동기화:** `<서브레포 루트>/CLAUDE.md`의 `병렬 개발: 비활성` 여부 + `git -C <서브레포 루트> check-ignore -q worktrees/` 확인 + 잔여 임시 워크트리 점검. `[2]~[6]` 선행 단계에서 메인 클론에 생성·수정된 미커밋 워크플로우 산출물(`docs/prd/`·`docs/research/`·`docs/tasks.md`)은 통합 워크트리로 이관해 `<통합브랜치>`에 초기 커밋한다(신규 미추적 파일은 이동, 기존 추적 파일은 통합 워크트리 복사·커밋 확인 후 메인 클론 `git checkout --`으로 `base` 원복 → 메인 클론 `base` 브랜치 clean 유지). 그 외 무관한 미커밋 변경이 메인 클론에 남아 있으면 병렬 `Wave` 발사 전 사전 확인 단계에서 즉시 fail-closed 중단·사용자 보고한다. 이후 메인이 `docs/tasks.md`를 갱신(`In Progress`/`Done`/재분류·소유 경로 보정)할 때마다 통합 워크트리에서 `<통합브랜치>`에 즉시 커밋(`git add docs/tasks.md && git commit`)해 clean 불변식을 유지한다
- **순차 `Wave`(1개 태스크):** 기존 절차 유지(통합 워크트리 `worktrees/<통합브랜치 슬래시→대시>/`에서 태스크 브랜치 생성 → 개발 서브에이전트 1인 위임 → 직접 빌드·테스트 검증 → 통합 브랜치 머지 → 메인이 `docs/tasks.md` 상태 갱신·즉시 커밋)
- **병렬 `Wave`(최대 2개 태스크):**
  1. 통합 브랜치 최신 커밋에서 임시 워크트리 2개 생성: `git -C <서브레포 루트> worktree add worktrees/<통합브랜치 슬래시→대시>-T-XX -b feat/T-XX-[slug] <통합브랜치>`
  2. 임시 워크트리 환경 준비(필요 시): gitignored 의존성·로컬 `.env`가 필요한 프로젝트는 lockfile 무변경 명령(`npm ci`·`uv sync --frozen` 등) 또는 로컬 `.env` 준비(단 `.env` 커밋·스테이징 금지, 제거 전 로컬 시크릿 정리). 설치·콜드 빌드 비용이 구현 시간을 초과하면 프로젝트 `CLAUDE.md`에 `병렬 개발: 비활성` 권장
  3. 런타임별 **개발 서브에이전트** 2인 동시 발사(1태스크/에이전트; Claude-Lead=Agent 툴 `subagent_type=general-purpose`, Codex-Lead=`spawn_agent`, Antigravity-Lead=`invoke_subagent` `TypeName: "self"`, `Workspace: "inherit"` + 명시적 워크트리 절대경로, `swarm` 금지; 동시 발사 불가 시 순차 fallback). 프롬프트에 자기 워크트리 경로·할당 태스크·허용 `소유 경로` 경계·**소유 경로 외 및 `docs/tasks.md` 수정 금지**·통합 브랜치 직접 조작 금지 명시. 유닛 테스트는 mock/standalone·동적 포트·격리 임시경로 전제
  4. 각 개발 서브에이전트는 자기 워크트리에서 구현·유닛 테스트 작성 및 실행·태스크 브랜치 커밋 완료 후 결과 반환
  5. **메인 직렬 머지·검증(태스크 ID 순, 1개씩):**
     - (a) 4단계 머지 전 검사: ① 메인 클론·통합 워크트리 `git status --porcelain` clean ② 태스크 워크트리 clean + `git rev-list --count <통합브랜치>..<태스크브랜치> >= 1` ③ `git diff --no-renames --name-only <통합브랜치>...<태스크브랜치>`(3-dot `merge-base` 기준이라 통합 브랜치의 `docs/tasks.md` 메타 커밋 미유입) ④ 소유 경로 외·`docs/tasks.md` 변경 0건 확인
     - (b) 통합 워크트리에서 `PRE_MERGE_SHA=$(git rev-parse HEAD)` 기록 후 `git merge --no-ff feat/T-XX-[slug]`
     - (c) **메인이 직접 빌드 + 전체 테스트 실행 검증** (에이전트 보고만 신뢰 금지; 실패 시 3조건 `PRE_MERGE_SHA` 안전 원복)
     - (d) `git log <통합브랜치> --oneline -3` 커밋 반영 확인
     - (e) 통과 시 임시 워크트리 제거(`git -C <서브레포 루트> worktree remove worktrees/<통합브랜치 슬래시→대시>-T-XX`) + **통합 워크트리**(`HEAD`=`<통합브랜치>`)에서 선택적 `git branch -d feat/T-XX-[slug]`(`-D` 금지) 및 `docs/tasks.md` 상태 `Done` 갱신·즉시 커밋(`git add docs/tasks.md && git commit`)
- **완료 게이트(`[7]→[8]`):** 전체 태스크 완료 + 해당 통합 브랜치 잔여 임시 워크트리(`worktrees/<통합브랜치 슬래시→대시>-T-*`) **0개** 확인(dirty 잔존 시 QA 진입 차단 + 사용자 보고)
- **`sync-skills.py` 정합:** `docs/skills/rp-dev.md` 본문에서 병렬 주체는 `개발 서브에이전트`, 비활성 키는 `병렬 개발: 비활성`을 사용해 `scripts/sync-skills.py`의 `Dev Agent→개발자` 치환으로 인한 의미 변조를 방지

### 3. `[11] rp-ship` · 3런타임 어댑터 정합성

- `rp-ship.md` §워크트리 정리: 통합 워크트리 정리 시 잔여 태스크 임시 워크트리(`worktrees/<통합브랜치 슬래시→대시>-T-*`) 함께 점검(clean 제거 + 필요 시 `git worktree prune`, dirty 보류 + 사용자 알림, `--force` 금지)
- `CLAUDE.md` · `AGENTS.md` · `GEMINI.md` · `docs/harness-workflow.md` · `README.md` 요약 동기화 (세부 규칙은 `docs/harness-dev.md` SSOT 링크 유지, `GEMINI.md` ≤16,000B 목표·≤24,000B CI / 합산 ≤36,000B CI 준수)

## 우선순위 · 구현 순서

1. **P0 (SSOT):** `docs/harness-dev.md` · `docs/harness-absolute-rules.md` 규칙 확정
2. **P1 (스킬 · 동기화):** `docs/skills/rp-task.md` · `docs/skills/rp-dev.md` · `docs/skills/rp-ship.md` 갱신 + `scripts/sync-skills.py --sync-claude-links`로 `.codex/skills/` · `.agents/skills/` 동기화
3. **P2 (어댑터 · 개요 · README):** `docs/harness-workflow.md` · `CLAUDE.md` · `AGENTS.md` · `GEMINI.md` · `README.md` 정합화

단일 PR(`feat/harness-parallel-dev-tasks`)로 일괄 ship한다.

## 영향 파일

| 파일 | 역할·변경 내용 |
|------|---------------|
| `docs/harness-dev.md` | SSOT: 워크트리 격리에 병렬 태스크 임시 워크트리·`.gitignore` 확인·`worktree prune` 추가; 태스크 분해(59행 런타임 중립 포함)에 연관관계·선행 계약 분리·순환 의존성 해소·`소유 경로`·공용 파일 체크리스트·`Wave`·`병렬 개발: 비활성` 추가; 개발 사이클(55·85~86행 정합화 포함)에 최대 2병렬 실행·부트스트랩·런타임 매핑·4단계 머지 전 검사·`PRE_MERGE_SHA` 안전 원복·충돌/실패 처리·잔여 워크트리 0개 게이트 추가 |
| `docs/harness-absolute-rules.md` | §배포·머지·브랜치 워크트리 격리(119행) 요약에 병렬 태스크 임시 워크트리·완료 시 0개 게이트·정리 원칙 1줄 반영 (`harness-dev.md` 링크 유지) |
| `docs/harness-workflow.md` | [6]·[7] 플로우 표기에 연관관계 분해·비충돌 최대 2병렬 개발 요약 반영 |
| `docs/skills/rp-task.md` | 절차·태스크 형식(`매핑 F-XX`·`소유 경로`·`Wave`·`통합 브랜치:` 앵커 보존)·완료 조건에 연관관계·선행 계약·순환 의존성·`Wave` 판정 반영 (`harness-dev.md` 링크) |
| `docs/skills/rp-dev.md` | `개발 서브에이전트`·`병렬 개발: 비활성` 표기 적용; 재진입 잔여 워크트리·`.gitignore` 점검, 병렬 `Wave` 절차·4단계 머지 전 검사·직렬 머지·`PRE_MERGE_SHA` 원복·실패/경합 fallback·절대 규칙(최대 2개)·완료 시 잔여 워크트리 0개 게이트 반영 |
| `docs/skills/rp-ship.md` | §워크트리 정리에 잔여 태스크 임시 워크트리(`worktrees/<통합브랜치 슬래시→대시>-T-*`) 점검·clean 제거·`worktree prune`·dirty 보류 반영 |
| `CLAUDE.md` | [6~7] 단계 요약 및 `worktrees/` 트리 설명 1줄 갱신 |
| `AGENTS.md` | Codex 변환 규칙·기본 운영에 비충돌 태스크 최대 2병렬(`spawn_agent`·순차 fallback) 요약 반영 |
| `GEMINI.md` | Antigravity 변환 규칙·기본 운영에 비충돌 태스크 최대 2병렬(`invoke_subagent` `Workspace: "inherit"` + 명시적 워크트리·`swarm` 금지·순차 fallback) 요약 반영 |
| `README.md` | 12단계 표 [6]·[7] 설명 정합화 |
| `.codex/skills/rp-{task,dev,ship}/SKILL.md` · `.agents/skills/rp-{task,dev,ship}/SKILL.md` | `scripts/sync-skills.py --sync-claude-links` 자동 동기화 산출물 |

## 검증

- **자동화·로컬 CI (머지 전):**
  - 필수 파일 존재, 전 `.md` ≤500줄, 바이트 예산(`GEMINI.md` ≤24,000B·목표 ≤16,000B, `AGENTS.md` ≤24,000B, 합산 ≤36,000B), 내부 링크 깨짐 0건, `GEMINI.md` `@` 인클루드 0건, 서브레포 직접 마크다운 링크 0건, 민감 정보 스캔 0건
  - `python3 scripts/sync-skills.py --check`, `python3 scripts/sync-codex-skills.py --check`, `python3 scripts/sync-skills.py --self-test`, `python3 scripts/token-usage.py --self-test`, `python3 .agents/hooks/sync-rp-skills.py --self-test` 전부 exit 0
  - 변환본 원문 보존 검사: `.codex/skills/rp-dev/SKILL.md` · `.agents/skills/rp-dev/SKILL.md`에서 `병렬 개발: 비활성` 및 `개발 서브에이전트`가 치환 변조 없이 보존됨을 grep 확인
  - 구 규칙 모순 잔존 검사: `grep -rnE "단일 워크트리|순차 진행|워크트리 1개|1개당 워크트리" docs/ CLAUDE.md AGENTS.md GEMINI.md README.md --exclude-dir=prd --exclude-dir=research` 결과 중 병렬 허용과 모순되는 고정 순차 문구 0건 확인
  - `rp-ship` 절차 2번 푸시 전 `README.md` 검증(5항목 평균 ≥8.0) 수행
- **독립 리뷰 (머지 전):**
  - Antigravity `invoke_subagent`(`TypeName: "self"`) `[4]` 기획 리뷰 ∥ `[5]` 엔지니어링 리뷰 병렬 통과(각 평균 ≥8.0, 최저 ≥7)
  - `[9-코드]` 코드 리뷰 통과(평균 ≥8.0, 최저 ≥7; 하네스 메타 변경이므로 인프라 축 skip)
- **사용자 검증 게이트 (내부 시범 사용 — 머지 전 드라이런 + 머지 후 실사용):**
  - **머지 전 드라이런 1 (`[6] rp-task` 판정):** 대표 분해 시나리오 4종(독립 2건 병렬 / 세그먼트 경계 `src/auth` vs `src/auth-admin`·상하위 `src/api` vs `src/api/auth.ts` / 공용 파일·`docs/tasks.md` 단독 `Wave` / 3건 이상 2+1 배치 분할)을 문서 규칙에 대조해 판정 일관성 100% 확인(불일치 시 규칙 보정).
  - **머지 전 드라이런 2 (`[7] rp-dev` git 워크트리 시퀀스):** `/tmp` 임시 git 저장소(로컬 bare `origin` 포함, 실행 후 즉시 삭제)에서 `check-ignore` → `[2]~[6]` 선행 문서(`docs/prd/`·`docs/tasks.md`) 통합 워크트리 이관·초기 커밋(메인 클론 clean 확인) → `worktree add` 2개 → 독립 커밋 → ① `git mv outside allowed/moved`의 `--no-renames` 탐지 및 신규 커밋 위반 파일 `git rm` 원복 ② untracked 잔존 차단 ③ 1번째 태스크 직렬 `--no-ff` 머지 + `docs/tasks.md` `Done` 갱신·커밋 → 2번째 태스크 검사 ① clean 통과 및 3-dot diff에 `docs/tasks.md` 미유입 확인 ④ 실패 시 `PRE_MERGE_SHA` 3조건 확인 + `git reset --merge "$PRE_MERGE_SHA"` 원복 후 1번째 태스크 커밋 보존 ⑤ 원격 푸시 완료 커밋의 `! git merge-base --is-ancestor HEAD origin/<통합브랜치>` 원복 차단(fail-closed) ⑥ 충돌 시 `git merge --abort` ⑦ `worktree remove` + 잔여 `-T-*` 0개 확인까지 전 명령 실측. 합격선: 명령 오류 0건 & 문서 기재 문법과 100% 일치(불일치 시 문서 즉시 보정).
  - **머지 후 내부 시범 사용 (서브레포 기능 PR 첫 3건 기준):** 합격선 = ① 예상 외 머지 충돌·통합 회귀 발생 PR ≤1건/3건, ② 소유 경로 위반 차단 발생 PR ≤1건/3건, ③ 3회 재시도 한도 초과 중단 0건. 미달 시 해당 프로젝트 `CLAUDE.md`에 `병렬 개발: 비활성` 적용 + `/rp-retro`로 규칙 보정 또는 PR revert.

## 롤백 전략

- **양방향 롤백:** 단일 PR(`feat/harness-parallel-dev-tasks`) `git revert`로 전체 문서·스킬을 즉시 단일 워크트리 순차 규칙으로 원복 가능. 실행 코드·DB 스키마·데이터 변경이 없어 롤백·롤포워드 100% 호환.
- **롤백 시 in-flight 서브레포 호환:** 이미 `소유 경로`·`Wave` 컬럼이 기재된 진행 중 `docs/tasks.md`는 추가 컬럼을 무시하고 기존 순차 절차로 그대로 완료 가능. 잔여 임시 워크트리가 있으면 clean 제거(dirty는 보류 후 사용자 정리) 및 `git worktree prune`으로 안전 복구.
- **재배포 없이 끄는 방법:** 대상 프로젝트 `<서브레포 루트>/CLAUDE.md`에 `병렬 개발: 비활성` 1줄 추가 시 하네스 수정 없이 해당 프로젝트만 즉시 순차 실행으로 복귀.
- **이상 판정 기준 (서브레포 기능 PR 1건 단위 측정):** CI `lint-docs` 실패, 스킬 동기화 `--check` 실패, 또는 머지 후 첫 3건의 서브레포 기능 PR 중 예상 외 머지 충돌·통합 회귀 2건 이상 · 소유 경로 위반 차단 2건 이상 · 3회 한도 초과 중단 1건 이상 발생 시 즉시 비활성화 후 규칙 재검토 또는 PR revert.
