---
description: '[7] 개발. 태스크별 반복 사이클. 통합 워크트리 기반 구현·테스트(비충돌 Wave 최대 2병렬)'
argument-hint: '[태스크 ID 또는 범위]'
---

# rp-dev

태스크별 개발 사이클.

## 트리거

- 태스크 분해 완료 후
- `/rp-dev` 명령

## 진입 시 1회 — 워크트리 + 통합 브랜치 + 사전 확인 (서브 레포 한정)

태스크 사이클 시작 전 1회 수행. **하네스 메타 레포 적용 외.** (Lite 트랙은 본 진입 절차·통합 워크트리 단일 순차 실행 유지, 병렬 `Wave`·임시 워크트리만 적용 외. `<서브레포 루트>` = 하네스 루트 오픈 시 `repositories/[project]`, 단독 오픈 시 `.`)

1. **사전 확인**: `<서브레포 루트>/CLAUDE.md`의 `병렬 개발: 비활성` 여부 + `git -C "<서브레포 루트>" check-ignore -q worktrees/` 확인. 미제외 시 기본 자동 경로 **(b)**: `(cd "<서브레포 루트>" && EXCLUDE=$(git rev-parse --git-path info/exclude) && mkdir -p "$(dirname "$EXCLUDE")" && (grep -qxF 'worktrees/' "$EXCLUDE" 2>/dev/null || printf '\nworktrees/\n' >> "$EXCLUDE"))` 실행 → `check-ignore` 재확인 + 1줄 통지(재확인 실패·`.gitignore` 수정 불가 저장소는 fail-closed 중단 + 경로 (a) 선행 PR 안내)
2. **베이스 감지**: 유저 미지정 시 `git -C "<서브레포 루트>" ls-remote --heads origin develop|main|master` 순 첫 존재 채택. origin·후보 전무 → 중단 + 사용자 질의
3. **최신화**: `git -C "<서브레포 루트>" fetch origin` (실패 시 중단·보고)
4. **통합 워크트리 생성**: 없으면 `git -C "<서브레포 루트>" worktree add worktrees/<통합브랜치 슬래시→대시> -b <통합브랜치> origin/[base]`. 메인 클론은 베이스 브랜치 clean 유지(통합 브랜치 체크아웃 금지). 신규 생성 시 메인 클론 `docs/tasks.md`(`rp-task` 산출) 앵커를 `통합 브랜치: \`<통합브랜치>\` (← <base>)` 로 기록(`rp-task` 산출 이전부터 잔존한 parent 표기와 불일치 시 fail-closed) → 5단계 이관·초기 커밋 포함. Lite·`tasks.md` 부재 시 생략 (`rp-ship` PR base 키 — [`rp-ship.md`](rp-ship.md) "PR base 자동 감지")
5. **초기 동기화**: `[2]~[6]` 선행 단계에서 메인 클론에 생성·수정된 미커밋 워크플로우 산출물(`docs/prd/`·`docs/research/`·`docs/tasks.md`)은 통합 워크트리로 이관해 `<통합브랜치>`에 초기 커밋(신규 미추적 파일은 이동, 기존 추적 파일은 통합 워크트리 복사·커밋 확인 후 메인 클론 `git checkout --` 원복). 신규 통합 워크트리 생성 시 `git -C "<통합워크트리>" check-ignore -v worktrees/` 출력 출처가 `.gitignore`가 아니면 통합 워크트리 `.gitignore`에 `worktrees/`를 함께 반영해 커밋한다(이관 산출물 0건이어도 단독 초기 커밋). 그 외 무관한 미커밋 변경이 메인 클론에 남아 있으면 병렬 `Wave` 발사 전 즉시 fail-closed 중단·사용자 보고
6. **재진입 · 잔여 워크트리 점검 (4상태 배타 분리)**: 통합 워크트리 존재 시 재사용 + `git fetch`. `[base]` = 통합 워크트리 `docs/tasks.md` 앵커의 parent 표기값(stale·원격 부재 시 `rp-ship` "앵커 stale fallback" 판정 동일 적용 → 결과로 갱신·커밋), 미표기면 유저 지정 > 기본 체인(유저 지정 시 parent 기록·커밋). 재진입 시 2단계 감지 결과는 본 채택값으로 대체, 표기값 ≠ 유저 지정이면 fail-closed + 사용자 질의 (clean이면 `git merge origin/[base]` 안내, merge 고정 — rebase·force-push 금지; 미커밋 변경 시 경고 후 사용자 선택). 잔여 `-T-*` 및 미머지 브랜치는 ① `clean && rev-list <통합브랜치>..HEAD == 0` → 안전 제거(`worktree remove` + `branch -d` + `worktree prune`; `Done`만 스킵, 미착수는 정상 실행) ② 미완료(`dirty` 또는 `rev-list > 0`) 임시 워크트리 → 보류 + 사용자 선택(`이어서 진행 / 확인 후 폐기·재생성 / 중단`; 이어서 진행은 **기존 임시 워크트리 직접 재사용** 후 머지 직후 `worktree remove`, 폐기·재생성 시 사용자 명시 확인 후에만 해당 `-T-XX` 한정 `--force`/`-D`) ③ 임시 워크트리 없는 미머지 로컬 브랜치 → 동일 3선택지(순차 재개는 통합 워크트리 `git checkout`, 병렬 복귀는 `worktree add <경로> <브랜치>` 후 `worktree remove`) ④ 빈 0커밋 로컬 브랜치 → `branch -d` 정리 후 정상 실행

→ 상세: [`../harness-dev.md`](../harness-dev.md) §워크트리 격리 · §태스크별 개발 사이클

## 절차 (`Wave` 단위)

> `<서브레포 루트>/CLAUDE.md`의 `병렬 개발: 비활성` 선언 · **Lite 트랙** · 레거시 `docs/tasks.md`(`소유 경로`·`Wave` 결측) 시 전 태스크 **순차 `Wave`** 실행. `docs/tasks.md` 상태·재분류 갱신은 **메인 전용**(Full 트랙 등록 태스크 한정 — **Lite 트랙은 기존 파일 존재 여부와 무관하게 무참조·무갱신**)이며 갱신 즉시 `<통합브랜치>`에 커밋해 clean 불변식을 유지한다.

### 순차 `Wave` (1개 태스크 · Lite 트랙, 통합 워크트리 내부)

1. Full 트랙은 `<통합브랜치>`에서 태스크 브랜치 생성(재진입 상태 ② 기존 임시 워크트리 재사용·상태 ③ 기존 브랜치 `checkout` 시 생성 생략). Lite 트랙은 별도 `T-XX` 브랜치 없이 통합 워크트리 단일 핫픽스 브랜치에서 직접 작업
2. 개발 서브에이전트 1인에 1태스크만 위임
3. 메인이 직접 빌드 + 전체 테스트 실행 검증 (에이전트 보고만 신뢰 금지)
4. 유닛 테스트 작성 + 실행 확인
5. 태스크 브랜치 사용 시 `<통합브랜치>`로 `--no-ff` 머지 + `git log` 검증 + 임시 워크트리 재사용 시 즉시 `worktree remove` + `docs/tasks.md`(Full 트랙 등록 시) `Done` 갱신·즉시 커밋
6. 검증 통과 시 다음 `Wave`/태스크 자동 진행

### 병렬 `Wave` (비충돌 최대 2개 태스크, 임시 워크트리 격리)

1. **임시 워크트리 생성**: `<통합브랜치>` 최신 커밋에서 최대 2개 생성 (`git -C <서브레포 루트> worktree add worktrees/<통합브랜치 슬래시→대시>-T-XX -b feat/T-XX-[slug] <통합브랜치>`). 필요 시 lockfile 무변경 환경 준비(`.env` 커밋·스테이징 금지, 제거 전 로컬 시크릿 정리)
2. **최대 2인 동시 발사**: 런타임별 개발 서브에이전트(Claude Agent 툴 / Codex `spawn_agent` / Antigravity `invoke_subagent` `TypeName: "self"`, `Workspace: "inherit"` + 워크트리 절대경로, `swarm` 금지; 불가 환경은 순차 fallback 허용)에 1태스크·워크트리 경로·허용 `소유 경로` 전달 (`소유 경로` 외·`docs/tasks.md` 수정 및 통합 브랜치 직접 조작 금지; mock/동적 포트 테스트 전제)
3. **각자 구현·커밋**: 각 개발 서브에이전트는 자기 워크트리에서 구현·유닛 테스트 실행·태스크 브랜치 커밋 완료 후 반환
4. **메인 직렬 머지·검증 (태스크 ID 순, 1개씩)**:
   - (a) 4단계 머지 전 검사: ① 메인 클론·통합 워크트리 clean ② 태스크 워크트리 clean + 커밋 ≥1 ③ `git diff --no-renames --name-only <통합브랜치>...<태스크브랜치>` ④ 소유 경로 외·`docs/tasks.md` 변경 0건
   - (b) `PRE_MERGE_SHA=$(git rev-parse HEAD)` 기록 후 `git merge --no-ff feat/T-XX-[slug]`
   - (c) **메인이 직접 빌드 + 전체 테스트 실행 검증** (에이전트 보고만 신뢰 금지)
   - (d) `git log <통합브랜치> --oneline -3` 확인
   - (e) 통과 시 임시 워크트리 제거(`git -C <서브레포 루트> worktree remove worktrees/<통합브랜치 슬래시→대시>-T-XX`) + **통합 워크트리**(`HEAD`=`<통합브랜치>`)에서 선택적 `git branch -d feat/T-XX-[slug]`(`-D` 금지) 및 `docs/tasks.md` `Done` 갱신·즉시 커밋
5. **충돌·실패·경합 처리** (SSOT [`../harness-dev.md`](../harness-dev.md) §충돌·실패·재진입 처리):
   - **소유 경로 위반:** Surgical 위반은 `BASE_SHA`+`git rm` 안전 원복 후 재투입; 불가피 공용 파일은 `docs/tasks.md` 순차 재분류·즉시 커밋 후 직렬 머지·잔여 워크트리 재검증
   - **통합 실패 (`4(c)`):** `PRE_MERGE_SHA` 3조건(원격 미푸시 포함) 확인 후 `git reset --merge "$PRE_MERGE_SHA"`(미충족 시 fail-closed). 1번째 실패 시 2번째 먼저 머지 확보, 1·2번째 공통으로 실패 워크트리에 `git merge <통합브랜치>` 반영 후 재투입(최대 3회)
   - **예상 외 충돌:** 통합 워크트리 `git merge --abort` → 필요 시 `docs/tasks.md` 소유 경로 갱신·즉시 커밋 → 새 개발 서브에이전트가 안전 충돌만 해소(최대 3회)
   - **포트·락 경합:** 3회 재시도 소진 없이 즉시 순차 fallback 전환 + `병렬 개발: 비활성` 권고 출력

## 절대 규칙

- **에이전트당 1태스크만 위임**
- **동시 실행 개발 서브에이전트 최대 2개** (비충돌 `Wave` 한정; `소유 경로` 외·`docs/tasks.md` 수정 및 통합 브랜치 직접 조작 **금지**)
- 테스트 코드 없이 커밋/머지 **금지**
- 테스트·빌드 미통과 시 다음 `Wave`/태스크 진행 **금지**
- `[7]→[8]` 전환 전 잔여 태스크 임시 워크트리(`worktrees/<통합브랜치 슬래시→대시>-T-*`) **0개 필수** (미완료(dirty·미머지) 워크트리 잔존 시 QA 진입 차단 + 사용자 보고)
- "급해서", "간단해서" 등 어떤 이유로도 예외 **불가**

## 테스트 규칙

- 비즈니스 로직·DB 접근 중심 (trivial 코드 제외)
- 프론트엔드: 빌드 통과 + 컴포넌트 렌더링 테스트
- 실패 시 새 개발 서브에이전트 자동 수정 (최대 3회; 포트·락 경합은 3회 소진 전 즉시 순차 fallback)
- **변경 영향 범위 테스트 필수**: 요청 기능뿐 아니라 그 변경으로 함께 수정·영향받은 다른 영역(호출처·재사용 모듈·인접 분기 등)에도 회귀 테스트 추가. "요청 기능만 통과 = 테스트 작성 끝" 금지
- **백엔드 변경은 2-게이트**(단위 + 읽기 endpoint API 응답 테스트) — [`../harness-backend-test-policy.md`](../harness-backend-test-policy.md)

## 태스크 완료 체크

- [ ] 소유 경로 외·`docs/tasks.md` 무단 변경 0건 (병렬 `Wave`)
- [ ] 테스트 코드 작성됨
- [ ] 메인이 직접 테스트 전체 통과·빌드 성공 확인
- [ ] 통합 브랜치 직렬 머지(태스크 브랜치 사용 시) + `git log` 검증 + 임시 워크트리 제거(임시 워크트리 사용 시) + `docs/tasks.md` 갱신 커밋(Full 트랙 등록 시)

## 스펙 변경 시

개발 중 스펙 변경 발생 시: PRD 문서 업데이트 → 변경 부분 기획/엔지니어링 리뷰 → 코드 작업. 문서 없이 코드 수정 금지. → [`../harness-dev.md` §스펙 변경 시 플로우](../harness-dev.md)

## 완료 조건

- 전체 태스크 완료
- 해당 통합 브랜치 잔여 태스크 임시 워크트리(`worktrees/<통합브랜치 슬래시→대시>-T-*`) **0개** 확인

## ▶ 자동 전환

전체 태스크 완료 즉시 `✓ [7] 개발 완료` 출력 후 **`/rp-qa` 자동 진입**.

→ 개발 상세: [`../harness-dev.md`](../harness-dev.md) (코드 작성 참고: 반복 로직은 추출 권장 · 파라미터로 합치기는 지양 — §코드 작성 참고)
