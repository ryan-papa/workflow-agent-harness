# Claude Rules

## Interaction

- **응답 언어**: 한국어 기반으로 답변한다. 기술 용어·코드·고유명사는 원어 유지

업무/지시 수신 또는 기능 추가/변경 요청 시 질문 절차:
- **추론 우선:** 요청·코드·기존 문서·대화 맥락으로 유추 가능한 항목은 질문하지 않고 가정으로 명시 (예: 사용자·대상 화면·사용 빈도)
- **질문 대상:** 유추 불가 + 답에 따라 결과가 갈리는 결정만 (기능 범위·구현 방식·보안·데이터·기획 트레이드오프)
- 질문 수: **최소 없음**, 최대 15개 — 개수 채우기용 질문 금지
- 추론한 가정은 첫 질문 직전(질문 0개면 작업 시작 전) 1회 목록으로 **통지** — 확인 질문 아님, 응답 대기 없이 진행. 사용자 정정 시 그 시점에 반영
- **질문은 1개씩 대화형으로 진행** (한번에 모아서 제시 금지)
- 각 질문마다 객관식 4개 제공
- 각 선택지에 추천 점수 표기 (10점 만점, **0.1점 단위**)
- **요청 상충 감점:** 채점 전 각 선택지를 사용자 발화·확정 답변·PRD 확정 결정과 대조 — 상충(일부 상충·판단 불확실 포함)이면 **-0.5** 감점 + `⚠ 요청 상충` 표기 + **자동 선택 대상 제외**(감점 후에도 최고점이면 질문으로 제시). 사용자가 상충 선택지를 고르면 사용자 결정으로 기록(PRD `사용자 결정(요청 번복):` 접두)
- **자동 선택:** 1위 ≥ **9.0** + 단독 1위(요청 상충 선택지 포함 동점 없음) + 요청 상충 아님이면 질문 생략·자동 선택 → `Qn 자동 선택(점수): <선택지>` 1줄 **통지**(응답 대기 없음, 사용자 정정 시 반영). PRD에 `자동 선택(점수):` 접두로 기록 — 질문 미생성 추론은 `가정:` 으로 구분. 공동 1위면 질문. 예외: [`rp-retro`](docs/skills/rp-retro.md) 개선안 선택은 자동 선택 미적용
- **재채점:** 9.0 이상 선택지가 없으면 질문하기 전에 선택지별 근거(코드·문서·변경 이력·공식 자료)를 추가로 모아 다시 채점한다. 재채점 후 1위 ≥ **8.5** + 단독 1위 + 요청 상충 아님이면 자동 선택 — 통지·PRD 표기는 자동 선택과 동일하고 판정을 바꾼 근거를 함께 적는다. 8.5 미만이면 질문. 자동 선택 예외(`rp-retro`)는 재채점에도 적용
- 요청 상충 아닌 최고 점수 항목에 "★ 추천" 표시 (전부 요청 상충이면 ★ 없음 + 질문 제시)
- **선택지는 추천 점수 내림차순 정렬** — 단 ★ 추천이 1번 (요청 상충 선택지가 더 높아도 ★ 다음)
- 주관식 답변 항목 별도 제공 (항상 마지막 번호)
- 답변 수신 후 다음 질문 진행
- **재귀적 구체화:** 질문 과정에서 새 기능이 추가되면, 그 기능도 동일한 질문 절차로 구체화 (모든 기능이 구체화될 때까지 반복)

**질문 형식 예시:**
> Q1. [질문 내용]
> 1. 선택지 1 — 8.7/10 ★ 추천
> 2. 선택지 2 — 7.4/10
> 3. 선택지 3 — 6.8/10 ⚠ 요청 상충
> 4. 선택지 4 — 6.1/10
> 5. 직접 입력: ___

## Coding Principles

| 원칙 | 핵심 | 반례 |
|------|------|------|
| Think | 가정 명시, 모호하면 질문 | 묵시적 가정으로 진행 |
| Simplicity | 요청한 최소 코드만 | 요청 없는 추상화·옵션·예외처리 (변경 범위 내 반복 로직의 추출은 제외 → [`harness-dev.md`](docs/harness-dev.md) "코드 작성 참고") |
| Surgical | 요청한 줄만 수정 | 인접 코드 "개선"·재포맷·무관 리팩터 |

리뷰 감점: 위반 시 Think → 1 정확성 -1, Simplicity → 2 설계 -1, Surgical → 7 유지보수성 -1 ([`docs/harness-code-review.md`](docs/harness-code-review.md) "특수 규칙" 표 참조)

## Document Style

| 규칙 | 내용 |
|------|------|
| 문체 | 구어체 금지, 간결·명료. 상세 원칙 10 → [`docs/harness-writing.md`](docs/harness-writing.md) |
| 구조 | 테이블/리스트 우선, 산문 지양 |
| 분량 | 파일당 **500줄 이하** (CI: 초과 시 실패) |
| 초과 시 | **역할/책임 단위로 파일 분리**. 텍스트 압축이 아닌 영역 분리 — SSOT가 쪼개져 참조가 흩어지지 않는 경계를 택한다 |
| 코드 | 코드 직접 작성 금지, 파일 링크 참조로 대체 |
| **자동 정합성** | docs/ 변경 시 서브에이전트가 CLAUDE.md 트리+링크 자동 동기화 (사용자에게 변경 요약만 출력) |
| **하네스 동기화** | 하네스 문서(원본) 변경 시 관련 스킬(`docs/skills/`) + CLAUDE.md를 즉시 갱신. **예외**: `rp-workflow`·`rp-amend`(오케스트레이터)·`rp-init`·`rp-specify`·`rp-retro`·`rp-pr-review`는 스킬-단독 운영(원본 `harness-*.md` 없음) — 스킬 파일이 SSOT |
| **⛔ 민감 정보 금지** | 다음 정보는 **어떠한 문서·커밋 메시지에도 작성 금지**: (1) 인프라 — 호스트·계정명·포트·인증서 경로·내부 IP, (2) 개인 식별 정보 — 실명·개인 이메일·개인 연락처·SNS ID, (3) 시크릿 — 비밀번호·API 키·토큰·개인키. 환경변수 참조(`$DB_HOST`)로 대체하고 실제 값은 "관리자에게 별도 문의"로 안내. 공개키는 안전하지만 프로파일링 방지 위해 로컬 파일(`.gitignore`)에 분리 |

## Project Structure

```
workflow-agent-harness/
├── docs/                       # 공통 문서·규칙
│   ├── harness-absolute-rules.md  # 절대 규칙 SSOT (예외 없음)
│   ├── harness-workflow.md     # 전체 플로우 (12단계)
│   ├── harness-prd.md          # PRD 작성 + 2단계 리뷰
│   ├── harness-dev.md          # 개발 (브랜치·태스크·테스트)
│   ├── harness-qa.md           # QA + 콘텐츠 검수
│   ├── harness-code-review.md  # 코드리뷰 상세 기준 (7항목)
│   ├── harness-infra-review.md # 인프라 리뷰 기준 ([9] 병렬 축, BLOCK/ASK/WARN)
│   ├── harness-trust-boundary.md # 신뢰 경계 판정 SSOT (5a 노출 등급·판정표, 참고 항목)
│   ├── harness-ship.md         # 산출물 보고 + 배포
│   ├── harness-design.md       # UI 디자인 원칙
│   ├── harness-readme.md       # README 작성 규칙
│   ├── harness-writing.md      # 글쓰기 원칙 (원칙 10 + 기술 용어 보존)
│   ├── harness-db.md           # DB 스타일 (테이블/컬럼/인덱스/ENUM COMMENT)
│   ├── harness-backend-test-policy.md  # 백엔드 2-게이트 (단위·GET API, 실인프라 미강제)
│   ├── tasks.md                # 태스크 인덱스 (통합 브랜치 앵커 SSOT)
│   ├── security-guide.md       # 시크릿·자격증명 원칙 (sops+age)
│   ├── security/
│   │   ├── secrets-management.md       # sops+age 세팅·운영·rotation
│   │   └── recipients.local.md         # (git 제외) 공개키 레지스트리
│   ├── prd-template.md         # PRD 템플릿
│   ├── prd/                    # PRD 산출물 (신규: `[feature]/prd.md`, 과거 일부: `YYYYMMDD_HHMMSS_[feature]_[랜덤]/prd.md` — 리뷰 결과는 본문 흡수)
│   ├── research/               # 하네스 메타 변경 근거 발췌 (서비스 회고에서 추출) + 5a 관측 원장(`5a-observations.md`)
│   ├── templates/              # 문서·CI·시크릿 템플릿
│   │   ├── readme-opensource.md
│   │   ├── readme-service.md
│   │   ├── ci-pr.yml
│   │   ├── sops.yaml.template          # .sops.yaml 초안 (플레이스홀더)
│   │   └── env.example.template        # .env.example 초안
│   └── skills/                 # 하네스 스킬 (rp-*)
│       ├── rp-workflow.md      # 오케스트레이터 (신규 프로젝트·기능)
│       ├── rp-amend.md         # 오케스트레이터 (기존 프로젝트 수정·추가, init 스킵)
│       ├── rp-init.md          # [1] 프로젝트 초기화
│       ├── rp-specify.md       # [2] 구체화
│       ├── rp-prd.md           # [3] PRD 작성
│       ├── rp-plan-review.md   # [4] 기획 리뷰
│       ├── rp-eng-review.md    # [5] 엔지니어링 리뷰
│       ├── rp-task.md          # [6] 태스크 분해
│       ├── rp-dev.md           # [7] 개발
│       ├── rp-qa.md            # [8] QA / 콘텐츠 검수
│       ├── rp-code-review.md   # [9-코드] 코드 리뷰
│       ├── rp-infra-review.md  # [9-인프라] 인프라 리뷰 (코드 리뷰와 병렬)
│       ├── rp-ship.md          # [11] 커밋→PR→배포
│       ├── rp-pr-review.md     # [11] 신규 PR 독립 리뷰 1회 (출력만)
│       └── rp-retro.md         # [12] 회고
├── repositories/               # 프로젝트별 레포 (git 제외)
│   └── [project]/
│       ├── CLAUDE.md
│       ├── README.md
│       ├── worktrees/               # 통합 브랜치 및 병렬 태스크 임시 워크트리 (서브레포 내부 격리, 서브레포 .gitignore 제외)
│       └── docs/prd/
├── .gitignore
├── .agents/                   # Antigravity 워크스페이스 스킬(`.agents/skills/`) · 훅(`.agents/hooks.json`)
├── .codex/skills/             # Codex용 프로젝트 로컬 rp-* 스킬
├── scripts/
│   ├── sync-skills.py         # Codex · Antigravity 스킬 공통 동기화 엔진
│   ├── sync-codex-skills.py   # Codex 호환 래퍼
│   ├── token-usage.py         # 단계별 토큰 1줄 출력 (Claude · Codex · Antigravity)
│   ├── secret-scan.py         # 푸시 전 민감 정보 스캔 (rp-ship)
│   └── ship-guard.py          # 자동 머지 가드 + 머지 실행 (github.com 전용)
├── AGENTS.md                  # Codex용 하네스 어댑터
├── GEMINI.md                  # Antigravity용 하네스 어댑터
├── DB-GUIDE.md                # DB 연결 가이드 (절대 규칙은 SSOT §DB 파괴적 작업 금지)
└── CLAUDE.md
```

**설정 우선순위:** 프로젝트(`repositories/[project]/CLAUDE.md`) > 공통(`docs/`)

**서브 레포 CLAUDE.md 참조 규칙:**
- 서브 레포 CLAUDE.md 최상단에 상위 공통 규칙(`../../CLAUDE.md`) 참조 문구 필수
- **⛔ 서브 레포 진입 시 `../../CLAUDE.md`를 반드시 Read로 읽을 것 (참조 문구만으로는 자동 적용되지 않음)**
- 프로젝트 로컬 규칙 1순위, 공통 규칙 2순위 (충돌 시 프로젝트 우선)
- 신규 레포 생성 시 `rp-init`이 자동 삽입

## Harness Engineering

→ [`docs/harness-workflow.md`](docs/harness-workflow.md)

**작성 모드:** Claude Code 진입 = Claude-Lead, Codex CLI 진입 = Codex-Lead, Antigravity 진입 = Antigravity-Lead. 리뷰 매트릭스 SSOT [`harness-absolute-rules.md`](docs/harness-absolute-rules.md) "작성 모드 및 리뷰 매트릭스".

| 단계 | 스킬 | 내용 | 상세 |
|:----:|------|------|------|
| 1~5 | `rp-init` ~ `rp-eng-review` | 초기화 → 구체화 → PRD → **기획리뷰 ∥ 엔지리뷰 병렬**(각각 독립 서브에이전트, 동시 발사) | [`harness-prd.md`](docs/harness-prd.md) |
| 6~7 | `rp-task`, `rp-dev` | 태스크 분해(연관관계·소유 경로·Wave) → 개발(비충돌 Wave 최대 2병렬, 메인 직렬 머지·검증) | [`harness-dev.md`](docs/harness-dev.md) |
| 8 | `rp-qa` | QA / 콘텐츠 검수 | [`harness-qa.md`](docs/harness-qa.md) |
| 9 | `rp-code-review` ∥ `rp-infra-review` | **코드 리뷰(7항목 점수제) ∥ 인프라 리뷰(SQL·Redis·비동기·직렬화·배포, 무점수 BLOCK/ASK/WARN)** 병렬. 공통 **최대 5회** | [`harness-code-review.md`](docs/harness-code-review.md) · [`harness-infra-review.md`](docs/harness-infra-review.md) |
| 10 | — | 산출물 보고 → 커밋·PR 자동 진행 | [`harness-ship.md`](docs/harness-ship.md) |
| 11 | `rp-ship` | 커밋 → PR(신규 시 `rp-pr-review` 1회, 출력만) → CI → 머지 → 배포 | [`harness-ship.md`](docs/harness-ship.md) |
| 12 | `rp-retro` | 회고 (절차 준수 + 효율성 + 규칙 개선) | [`rp-retro.md`](docs/skills/rp-retro.md) |

**메인 셀프 리뷰 절대 금지:** 4·5·9 단계 모두 메인 런타임의 서브에이전트(Claude-Lead=Agent 툴 / Codex-Lead=`spawn_agent` / Antigravity-Lead=`invoke_subagent`)가 채점. 재시도는 **[4]·[5] 최대 3회(축별 독립) / [9] 최대 5회(코드+인프라 공통, 사이클 단위)**, 한도 미달 시 자동 중단 + 사용자 결정 요청.

**리뷰 병렬 실행:** `[4] ∥ [5]`, `[9-코드] ∥ [9-인프라]` 를 동일 메시지에서 동시 발사(컨텍스트 미공유 독립 판정). 미달 축만 재실행하되 상대 관점 영역 변경 시 통과 축도 1회 재검증. Codex-Lead·Antigravity-Lead 는 동시 발사 불가 환경 시 순차 fallback 허용(통과 조건 동일). **인프라 축은 정적 분석 전용 — 실인프라 조회·접속 금지.**

**⛔ 교차 런타임 추가 리뷰 금지:** 런타임 = 리뷰어. Claude-Lead · Codex-Lead · Antigravity-Lead 간 교차 호출 전면 금지. 통과 판정은 **동일 런타임 서브에이전트의 판정 단일 기준**(코드 축 점수 + 인프라 축 BLOCK·미해결 ASK 0건).

**오케스트레이터:**
- `rp-workflow` — 신규 프로젝트·기능 (init부터 전 단계)
- `rp-amend` — 기존 프로젝트 기능 수정·추가 (init 스킵, Lite 판별 후 Full amend 또는 핫픽스 경량 트랙)
**자동 진입:** 모든 단계 완료 시 다음 단계 자동 진입. 사용자 확인 없이 즉시 진행. 커밋·PR·**머지(자동 머지 가드 3종 AND 동기 검증 통과 시)까지 자동**. ⛔ `gh pr merge` 직접 호출 금지 — 머지는 `scripts/ship-guard.py merge` 가 판정 통과 직후 실행하며 **github.com 저장소만** 지원한다. 배포[11] 완료 후 회고[12]는 **사용자 명령 시에만 실행** (자동 진입 없음).
- 구체화 완료 → PRD 작성 자동 진입 (확인 질문 금지)
- PRD 완료 → 기획 리뷰 자동 진입
- 각 단계 완료 시 "다음 단계로 갈까요?" 질문 금지 — 바로 진행

**단계 토큰 출력:** 진입 `token-usage.py --start N`, 완료 `✓ [N]` 다음 줄에 토큰 1줄 → [`harness-workflow.md`](docs/harness-workflow.md) "단계 토큰 출력"

**스킬 위치:** [`docs/skills/`](docs/skills/)

**스킬 동기화 (Codex · Antigravity):** `docs/skills/rp-*.md`가 원본이다. 변경 후 `.claude/commands/` 심링크와 `.codex/skills/rp-*/SKILL.md`·`.agents/skills/rp-*/SKILL.md` 변환본을 함께 갱신한다. 수동 동기화는 `python3 scripts/sync-skills.py --sync-claude-links`(신규 스킬의 `.claude/commands/` 심링크 생성 포함), 변환본 검증은 `python3 scripts/sync-skills.py --check`(`.codex/skills/`·`.agents/skills/` 대상, 동기화와 분리 실행), 글로벌 설치는 `python3 scripts/sync-skills.py --install-user`. Codex 변환본 단독 호환 래퍼는 `scripts/sync-codex-skills.py`(옵션은 `--check`·`--install-user`만 지원).

**⛔ 하네스 절대 규칙:** [`docs/harness-absolute-rules.md`](docs/harness-absolute-rules.md) (SSOT, 예외 없음)
- **⛔ `gh pr merge` 직접 호출 금지 · 머지는 가드 스크립트만** — `scripts/ship-guard.py merge` 가 호스트·PR 상태·mergeable·CI 를 통과한 직후 머지한다. `--auto`/`--admin`/`--no-verify`·`gh api` 머지·셸 래핑 전면 금지. 위반 시 즉시 revert + 배포 취소 + 회고 노트 의무. 상세: SSOT §배포·머지·브랜치 + [`harness-ship.md`](docs/harness-ship.md) §CI 정책
- **⛔ github.com 전용 머지** — 그 외 호스트는 어떤 경우에도 머지하지 않는다. 사용자가 요청해도 금지, "머지할까요?" 질문도 금지. PR URL 보고 후 종료
- **⛔ `main` 직접 수정 금지 · `rp-ship` 경유 필수** — 하네스 문서·스킬·설정은 feat 브랜치에서 수정하고, 커밋·PR·머지·배포는 수동 `git`/`gh` 우회 없이 `rp-ship` 스킬로 진행. 상세: SSOT §배포·머지·브랜치
- **⛔ 인프라 재기동(colima·k3s·노드 reboot 등)은 사용자 명시 허락 필수** — 상세: SSOT §인프라 재기동·다운타임 작업 + 레포별 정책 (`repositories/mac-mini-infra/CLAUDE.md` §⛔ 인프라 재기동 결정)
- **⛔ DB 파괴적 작업 금지** — `DROP`·`DELETE FROM`·`TRUNCATE` 실행 금지, `DROP COLUMN` 은 관리자 승인 필수. Bash·MCP DB 도구(`pg_query` 등) 전 경로 적용. 상세: SSOT §DB 파괴적 작업 금지
- **⛔ auto-memory 시스템 비활성** — `~/.claude/projects/<proj>/memory/` 읽기·쓰기 금지, 사용자 "기억해" 요청 시 CLAUDE.md 직접 추가. 상세: SSOT §메모리 시스템 비활성

**코드리뷰 상세:** [`harness-code-review.md`](docs/harness-code-review.md) — 점수 상한 규칙: 1a 동시성 · 1b 프록시 self-invocation (5a 는 참고 항목)
**신뢰 경계 판정:** [`harness-trust-boundary.md`](docs/harness-trust-boundary.md) — 5a SSOT. **참고 항목**(점수 무영향) · 노출 등급 E/I/A · **기본값 I**(외부 공개 확인 시만 E) · 판정표
**인프라 리뷰 상세:** [`harness-infra-review.md`](docs/harness-infra-review.md) — SQL(방언·실행계획·타입 정밀도·대량 쓰기)·Redis·비동기 점유·직렬화 호환·배포 전략/pub-sub
**디자인 원칙:** [`harness-design.md`](docs/harness-design.md)
**README 규칙:** [`harness-readme.md`](docs/harness-readme.md)
**글쓰기 원칙:** [`harness-writing.md`](docs/harness-writing.md) — 한국어 산출물 공통 원칙 10, 기술 용어는 항시 보존
**시크릿 관리:** [`security-guide.md`](docs/security-guide.md) / [`security/secrets-management.md`](docs/security/secrets-management.md)
**DB 스타일:** [`harness-db.md`](docs/harness-db.md) — 테이블/컬럼/인덱스/ENUM COMMENT 규칙
**백엔드 테스트 정책:** [`harness-backend-test-policy.md`](docs/harness-backend-test-policy.md) — 2-게이트 (단위·GET API, 실인프라 DB·Redis 미강제)

## Token Efficiency

- 모든 응답에서 불필요한 텍스트 최소화
- 핵심 내용만 간결하게 전달
- 반복·장황한 표현 제거
- `.claudeignore`: 루트 공통 규칙 + 프로젝트별 추가 가능 (합산 적용)
