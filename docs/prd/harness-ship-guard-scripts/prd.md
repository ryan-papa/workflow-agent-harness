# PRD — ship 가드 스크립트화 + github.com 전용 자동 머지

**유형:** 하네스 메타 변경

> 간소 PRD (r3 — [4]·[5] 지적 반영). 전수 점검 정비(`harness-audit-cleanup`)의 후속. 문서로만 강제하던 ship 구간 검사를 스크립트로 옮기고, 사용자 추가 지시 2건(github.com 전용 자동 머지, `rp-pr-review` 대기 제거)을 반영한다. PR base 감지 스크립트화는 다음 PR 로 분리한다.

## 변경 이유

| # | 문제 | 영향 |
|:-:|------|------|
| 1 | 민감 정보 스캔이 [9] 에서 `git diff --cached` 를 본다([`rp-code-review.md`](../../skills/rp-code-review.md) "민감 정보 스캔"). [9] 시점에는 스테이지된 변경이 없어 항상 빈 결과 | 검사가 있다고 믿지만 실제로는 없음. 직전 PR 에서 계정명이 든 로컬 경로 2건이 추적 파일에서 발견됨 |
| 2 | 머지 가드 3종이 산문 절차. 모델이 매번 읽고 수동 실행 | 단계 누락·오판 여지. 같은 규칙이 4개 문서에 반복 서술 |
| 3 | 자동 머지가 저장소 호스트를 가리지 않는다 (사용자 지시: github.com 만 지원, 그 외는 어떤 경우에도 머지 금지) | 사내 호스트 저장소에서 에이전트가 머지할 수 있음 |
| 4 | `rp-ship` 이 `rp-pr-review` 결과를 머지 전에 출력하려고 최대 30분 대기 (사용자 지시: 리뷰는 별개, 머지 조건 충족 시 대기 없이 머지) | 출력 전용 리뷰가 머지를 지연 |
| 5 | `rp-prd` 의 완료 조건·자동 전환이 Lite 분기를 모른다 (직전 PR 독립 리뷰 Medium 지적) | `rp-amend` 의 Lite 통합 리뷰와 충돌 |

## 결정

### 민감 정보 스캔

| # | 항목 | 결정 | 구분 |
|:-:|------|------|------|
| E1 | 스크립트 | `scripts/secret-scan.py --base <ref>`(필수 인자). 대상 = `<ref>...HEAD` 추가 줄 + `<ref>..HEAD` 커밋 메시지 + 작업 트리의 스테이지·미스테이지 추가 줄. 미추적 파일은 대상 아님(커밋하려면 스테이지되므로 그때 잡힘). 바이너리는 git diff 가 본문을 내지 않아 자연 제외 | 사용자 결정(Q3) |
| E2 | 종료 코드 | 0 = 히트 없음 / 1 = 히트(`파일:줄 패턴명`, 값은 앞 4자만 표시) / 2 = 오류(base ref 부재·git 실패·allow 파일 오류). **1·2 모두 차단** | 가정: fail-closed |
| E3 | 패턴 | **고정 형식**(allow 적용 불가): 개인키 헤더, GitHub 토큰, AWS 액세스 키, age 비밀키. **일반**: 비밀번호·API 키·secret·token 대입(값이 8자 이상 리터럴 — 따옴표 값, 또는 설정·문서 파일의 비따옴표 값), 이메일(`example.*`·`noreply` 계열 제외), age 공개키, 로컬 홈 경로(`/Users/<name>`·`/home/<name>`·`-Users-<name>-`) | 가정 |
| E4 | 오탐 처리 | 값이 플레이스홀더(`$VAR`·`${VAR}`·`<...>`·`***`·환경변수 참조)면 제외. 저장소 루트 `.secret-scan-allow`(줄당 정규식 1개, `#` 주석)에 맞는 줄은 일반 패턴에서만 제외. 빈 문자열에 맞는 항목은 오류(exit 2). 빈 문자열·임의 줄에 맞는 항목도 오류. allow 파일이 base 와 다르면(미추적 포함) 유효 항목 전체를 출력. **에이전트는 사용자 승인 없이 allow 항목을 추가하지 않는다** — 오탐이면 히트 목록을 보고하고 승인받은 뒤 추가. 고정 형식 패턴이 정당한 픽스처에 걸리면 중단 + 보고하고 푸시는 사용자가 직접 한다(문자열을 쪼개 우회하지 않는다) | 가정: 차단형 검사의 탈출구 + 무력화 방지 |
| E5 | 실행 시점 | `rp-ship` 에서 ① 커밋 직전(`git add` 후) ② **매 `git push` 직전**(README 수정 커밋·컨플릭트 해소 재푸시 포함). 스캔 전 `git fetch origin` 후 `--base origin/<base>` 를 쓴다. 히트가 미푸시 tip 커밋에 있으면 그 커밋을 다시 만든다. tip 이 아닌 커밋이거나 이미 푸시된 커밋이면 중단 + 사용자 보고. `rp-code-review` 의 스캔 절은 삭제하고, 그 절의 "개인 식별 정보는 정적 패턴으로 못 잡으니 커밋 메시지·문서 제목은 직접 확인" 문구는 `rp-ship` 으로 옮긴다 | 사용자 결정(Q3) |

### 머지 가드

| # | 항목 | 결정 | 구분 |
|:-:|------|------|------|
| E6 | 스크립트가 머지까지 실행 | `scripts/ship-guard.py merge <PR> --base <기대 base>` 가 아래 판정을 모두 통과한 직후 같은 프로세스에서 `gh pr merge <PR> --merge --delete-branch --match-head-commit <검증한 SHA>` 를 실행한다. `check` 하위 명령은 판정만 한다. **에이전트의 `gh pr merge` 직접 호출은 전면 금지** — `.claude/settings.json` `permissions.deny` 를 `Bash(gh pr merge*)`·`Bash(gh * pr merge*)` 로 넓히고 `gh api` 머지 엔드포인트 호출(`Bash(gh api*pulls/*/merge*)`)과 GraphQL 머지 mutation 도 deny 한다. deny 는 명령 문자열 전체에 맞으므로 PR 본문·코멘트는 `--body-file` 로만 전달한다(본문에 머지 명령 문자열이 있으면 인라인 `--body` 가 차단됨) | 자동 선택(9.1): 1회차 엔지니어링 리뷰 Critical 반영 — 판정만 하는 안은 직접 호출 경로가 열려 있어 호스트 차단을 강제하지 못함 |
| E7 | 판정 순서 | ① 호스트 ② PR 상태(OPEN·비-draft·base = 기대값, head SHA 기록) ③ mergeable(`UNKNOWN` 은 3초 간격 5회 재조회) ④ CI ⑤ 재확인(mergeable·OPEN·base·head SHA 불변) ⑥ 머지 | 자동 선택(9.1) |
| E8 | CI 판정 | `gh pr checks <PR> --json name,bucket` 으로 조회 — 종료 코드가 0 이 아니어도 JSON 이 나오면 그 내용으로 판정하고, "체크 없음" 오류는 0건으로, 그 외 실패만 `GH_ERROR` 로 본다. 체크 1건 이상 → 미종결이 없어질 때까지 10초 간격 대기 → 전부 `pass`·`skipping` 이어야 통과. 체크 0건 → base·head 양쪽에 워크플로우 파일이 0건이면 통과(CI 없음), 워크플로우가 있으면 120초까지 체크 등록을 기다리고 그래도 0건이면 `CI_NO_CHECKS`. 워크플로우 유무는 로컬 디렉터리가 아니라 원격 ref 로 조회 | 가정 |
| E9 | 대기 상한 | `--timeout`(기본 540초) 은 스크립트 1회 실행 전체의 기한. 초과 시 `CI_TIMEOUT`. 재실행은 멱등. `rp-ship` 은 명령 실행 제한을 600초로 지정해 호출한다 | 가정 |
| E10 | 출력 | 마지막 줄 1개: `GUARD: MERGED` / `GUARD: PASS`(`check`) / `GUARD: BLOCK — <코드>`. exit 0 = 통과, 1 = 차단. `gh` 호출 실패는 `GH_ERROR` 차단 | 가정 |
| E11 | 명칭 | 문서의 "자동 머지 가드 3종 AND(CI · base · MERGEABLE)" 명칭은 유지. 호스트 검사는 그 선행 조건으로 서술. `gh pr checks --watch` 3단계 수동 절차 서술은 스크립트 호출로 대체하고, `--auto`·`--admin`·`--no-verify` 금지와 위반 시 revert 규칙은 유지 | 가정: 문서 변경 최소화 |

| 코드 | 뜻 | `rp-ship` 후속 동작 |
|------|----|--------------------|
| `HOST` | github.com 아님·판정 불가 | E12 |
| `CONFLICT` | `CONFLICTING` | 기존 "자동 해소" 절차 1회 → 재푸시(스캔 포함) → 스크립트 재실행. 2회째면 중단 + 보고 |
| `CI_TIMEOUT` | 대기 상한 초과 | 스크립트 재실행 — 최대 3회, 초과 시 중단 + 보고 |
| `STATE` · `BASE` · `MERGEABLE_UNKNOWN` · `CI_FAIL` · `CI_NO_CHECKS` · `HEAD_MOVED` · `MERGE_FAILED` · `GH_ERROR` | 그 외 | 중단 + PR OPEN 유지 + 사용자 보고 |

### github.com 전용

| # | 항목 | 결정 | 구분 |
|:-:|------|------|------|
| E12 | 규칙 | 저장소 호스트가 `github.com` 일 때만 머지한다. 그 외는 **에이전트가 어떤 경로로도 머지하지 않는다** — `rp-ship` 안팎, 사용자의 머지 요청, `RP_SHIP_MANUAL=1` 승인 경로 모두 포함. "머지할까요?" 등 확인 질문도 금지. `rp-ship` 은 CI 를 기다리지 않고 PR URL 을 보고한 뒤 `✓ [11] PR 생성 완료 — github.com 외 호스트는 머지 미지원` 을 출력하고 끝낸다(배포 확인·워크트리 정리 없음 — 사용자가 머지한 뒤의 워크트리 정리는 다음 `rp-dev` 진입 시 재확인에 맡긴다) | 사용자 결정 |
| E13 | 호스트 판정 | `gh pr view <PR> --json url` 의 호스트, `git remote get-url origin` 의 호스트, 환경변수 `GH_HOST`(설정된 경우) 를 소문자 정확 비교해 **전부** `github.com` 일 때만 통과. 하나라도 조회 실패·불일치면 `HOST`. `https://user@host/…`·`git@host:…`·`ssh://…` 형식을 파싱한다 | 가정: 판정 불가 = 차단 |
| E14 | `RP_SHIP_MANUAL=1` | `check` 로 판정 → 보고 → 사용자 승인 → `merge` 실행. 승인 경로도 스크립트를 거치므로 호스트 차단이 그대로 적용 | 가정 |
| E15 | 잔여 한계 | deny 는 Claude Code 에만 있다. Codex·Antigravity 는 어댑터 절대 규칙 + 스크립트로 막는다. `gh api` 로 머지 엔드포인트를 직접 부르는 호출은 deny 1건으로 막지만, `bash -c`·`env`·절대 경로로 감싼 호출은 deny 문자열에 맞지 않을 수 있다(절대 규칙 위반으로 명시). deny 는 하네스 루트 설정이라 서브 레포를 루트로 연 세션에는 적용되지 않는다. ssh 호스트 별칭 origin 은 실제 github.com 이어도 `HOST` 로 차단된다(안전 방향). 워크플로우가 여럿일 때 일부 체크만 등록된 시점에 판정될 수 있다(현행 절차와 같은 한계) | 가정 |

### 그 외

| # | 항목 | 결정 | 구분 |
|:-:|------|------|------|
| E16 | `rp-pr-review` | 신규 PR 직후 백그라운드 발사는 유지. **머지는 리뷰 결과를 기다리지 않는다.** 결과가 ship 완료 전에 오면 그때, 이후에 오면 도착 시점에 출력. 백그라운드 통지가 없는 런타임은 머지 뒤에 리뷰를 실행·출력 | 사용자 결정 |
| E17 | 스크립트 위치 | 하네스 루트 `scripts/`. 서브 레포 ship 은 대상 레포를 작업 디렉터리로 두고 하네스 루트 경로로 호출. 하네스 루트 = 환경변수 `RP_HARNESS_ROOT`, 없으면 대상 레포 루트에서 위로 올라가며 `scripts/ship-guard.py` 가 있는 첫 디렉터리. `.secret-scan-allow` 는 대상 레포 루트 기준. 스크립트를 찾지 못하면 푸시·머지를 중단하고 보고 | 가정: fail-closed |
| E18 | `rp-prd` Lite 전환 | 자동 전환에 "Lite 는 `rp-amend` 통합 리뷰로 복귀([4]·[5] 미진입)" 예외 추가. 완료 조건의 F-XX·기획 리뷰 문구는 Full PRD 한정 표기. 스킬 `description` 과 `harness-prd.md` 간소 PRD 표 문구에 Lite 반영 | 가정: 직전 PR 리뷰 지적 반영 |
| E19 | CI | `ci.yml` self-test 단계에 두 스크립트의 `--self-test` 추가 | 가정: 기존 관례 |

| 기각 대안 | 사유 |
|----------|------|
| 스캔을 [9] 에 두고 명령만 수정 | [9] 이후 추가된 변경(리뷰 반영분·README 수정)이 빠짐 |
| CI 에도 스캔 추가 | 사용자 결정(Q3 = 1번). 서브 레포마다 설정 증가 |
| 가드는 판정만, 머지는 스킬이 호출 | 직접 호출 경로가 남아 호스트 차단을 강제하지 못함. 판정과 머지 사이 시간차도 생김 |
| `gh pr merge` 를 훅으로 가로채 호스트 검사 | 런타임마다 훅 구현이 필요. deny + 스크립트가 더 단순 |

비-스코프: PR base 자동 감지 스크립트화(다음 PR). 통합 브랜치 대상 PR 처럼 워크플로우는 있으나 해당 PR 에 체크가 붙지 않는 경우는 `CI_NO_CHECKS` 로 차단한다 — 현행 문서 절차와 같은 결과이며, 완화는 다음 PR 에서 base 감지와 함께 정의한다. `pull_request` 트리거 없는 워크플로우만 있는 저장소도 같은 차단·같은 대응이다. 그동안의 대응은 `RP_SHIP_MANUAL=1` 이 아니라 사용자가 직접 머지하는 것이다(스크립트가 같은 사유로 차단하므로).

## 영향 파일

| 파일 | 변경 |
|------|------|
| `scripts/secret-scan.py` (신규) | E1~E4 + `--self-test` |
| `scripts/ship-guard.py` (신규) | E6~E10·E13 + `--self-test` |
| `.claude/settings.json` | E6 deny 교체(직접 호출 2건 + `gh api` 머지 2건) |
| `docs/skills/rp-ship.md` | E5 스캔 단계, 단계 6~8 을 스크립트 호출로 대체, 코드별 후속 동작, E12·E14·E16·E17 |
| `docs/skills/rp-code-review.md` | E5 스캔 절·호출 문구 삭제 |
| `docs/skills/rp-pr-review.md` | E16 연동 표 |
| `docs/skills/rp-prd.md` · `docs/harness-prd.md` | E18 |
| `docs/harness-absolute-rules.md` · `docs/harness-ship.md` | E6·E11·E12·E16 정책 |
| `docs/harness-workflow.md` · `docs/skills/rp-retro.md` | E11 머지 명령 표기(직접 호출 → 스크립트) |
| `CLAUDE.md` · `AGENTS.md` · `GEMINI.md` | E6·E12 절대 규칙 요약, 트리(`scripts/`) |
| `README.md` | 트리(`scripts/`), 자동 머지 설명에 github.com 전용 |
| `.github/workflows/ci.yml` | E19 |
| `.codex/skills/` · `.agents/skills/` | `sync-skills.py` 재생성 |

`.secret-scan-allow` 는 이번 PR 에서 만들지 않는다(self-test 의 양성 문자열은 실행 시 조립해 스캔에 걸리지 않게 한다).

## 롤백 전략

PR 머지 커밋을 `git revert -m 1` 한 PR 로 되돌린다. 되돌리면 (1) `rp-ship` 이 이전의 문서 수동 절차와 `gh pr merge` 직접 호출로 돌아가고 (2) 호스트 차단이 사라지며 (3) 민감 정보 스캔은 다시 실효 없는 [9] 절로 돌아간다. 되돌린 기간에는 github.com 이 아닌 저장소에서 `rp-ship` 머지 단계를 실행하지 않는다. 스크립트는 저장소 데이터를 바꾸지 않아(머지 1회 호출 외) 별도 복구가 없다. revert PR 자체는 되돌리기 전 스크립트로 머지한다. 스크립트가 동작하지 않아 되돌리는 경우에는 에이전트의 직접 머지가 deny 로 막혀 있으므로 수정·revert PR 을 사용자가 직접 머지한다.

## 검증

| 검증 | 방법 |
|------|------|
| 스캔 self-test | 임시 git 저장소(전역 git 설정 차단, 작성자 인라인 지정)에서: 패턴별 양성 검출 / 플레이스홀더·삭제 줄 미검출 / 커밋분·스테이지·미스테이지·커밋 메시지 4경로 검출 / 미추적 미검출 / allow 가 일반 패턴만 제외하고 고정 형식은 못 끔 / 빈 문자열 매칭 allow → exit 2 / base ref 부재 → exit 2 |
| 가드 self-test | `gh`·`git`·sleep 을 주입 함수로 분리해 가짜 응답으로 검증: 정상 → `MERGED` + 머지 인자에 `--match-head-commit` / 호스트(사내 호스트·`github.com.evil.com`·`mygithub.com`·`GH_HOST` 불일치·조회 실패 → `HOST`, userinfo https·`git@`·`ssh://` 형식의 github.com → 통과) / draft·CLOSED → `STATE` / base 불일치 → `BASE` / `CONFLICTING` → `CONFLICT` / `UNKNOWN` 5회 → `MERGEABLE_UNKNOWN` / 체크 실패 → `CI_FAIL` / 미종결 지속 → `CI_TIMEOUT` / 0건 + 워크플로우 없음 → 통과 / 0건 → 대기 중 등장 → 평가 / 0건 지속 + 워크플로우 있음 → `CI_NO_CHECKS` / CI 후 head SHA 변경 → `HEAD_MOVED` / `check` 는 머지 미호출 / 차단 시 머지 미호출 |
| 실저장소 확인 | 이 저장소에서 `secret-scan.py --base origin/main` exit 0. 본 PR 을 `ship-guard.py merge` 로 머지 |
| deny 대조 | `gh pr merge 1 --merge`·`gh -R o/r pr merge 1` 이 deny 패턴에 맞고 `gh pr view`·`python3 scripts/ship-guard.py merge 1 --base main` 은 맞지 않음. 본문에 머지 명령 문자열이 든 인라인 `--body` 호출이 맞는다는 것(→ `--body-file` 의무의 근거)도 확인 |
| 기존 검사 | `sync-skills.py --check`·기존 3종 self-test·500줄·바이트 예산·내부 링크 |
| 규칙 존재 | github.com 전용 문구가 SSOT·`rp-ship`·3개 어댑터에 존재. `rp-code-review.md` 에 `git diff --cached` 0건. `rp-ship.md`·`rp-pr-review.md` 에 "머지 전 결과 출력"·"머지 판정 전 결과 출력" 0건. 스킬·원본 문서에 에이전트가 직접 실행하는 `gh pr merge <num> --merge` 지시 0건(금지 패턴 서술 제외). `rp-prd.md` 자동 전환에 Lite 예외 존재. `rp-ship.md` 에 `RP_SHIP_MANUAL=1` 의 check → 승인 → merge 순서와 스크립트 부재 시 중단 문구 존재. `rp-workflow.md`·`rp-amend.md` 의 [11] 완료 서술이 E12 종료 문구와 충돌하지 않음 |
