#!/usr/bin/env python3
"""rp-ship 자동 머지 가드. 판정을 모두 통과한 직후 같은 프로세스에서 머지한다.

  ship-guard.py merge <PR> --base <기대 base>   판정 + 머지
  ship-guard.py check <PR> --base <기대 base>   판정만

판정 순서: 호스트(github.com 전용) → PR 상태·base → mergeable → CI → 재확인 → 머지.
마지막 줄: GUARD: MERGED / GUARD: PASS / GUARD: BLOCK — <코드>. exit 0 = 통과, 1 = 차단.

차단 코드: HOST STATE BASE CONFLICT MERGEABLE_UNKNOWN CI_FAIL CI_NO_CHECKS CI_TIMEOUT
          HEAD_MOVED MERGE_FAILED GH_ERROR
에이전트는 gh pr merge 를 직접 호출하지 않는다 — 머지는 이 스크립트만 실행한다.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from urllib.parse import urlparse

ALLOWED_HOST = "github.com"
PR_FIELDS = "url,state,isDraft,baseRefName,headRefOid,mergeable"
UNKNOWN_RETRIES = 5
UNKNOWN_INTERVAL = 3
CI_INTERVAL = 10
CHECK_REGISTER_GRACE = 120
DEFAULT_TIMEOUT = 480  # CI 대기 기한. 이후 재확인·머지에 실행 제한(600초)까지 여유를 둔다


class Block(Exception):
    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(code)
        self.code = code
        self.detail = detail


class Runtime:
    """외부 호출 경계. self-test 는 이 클래스를 가짜로 바꿔 끼운다."""

    def run(self, cmd: list[str]) -> tuple[int, str, str]:
        proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
        return proc.returncode, proc.stdout, proc.stderr

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)

    def now(self) -> float:
        return time.monotonic()

    def env(self, name: str) -> str | None:
        return os.environ.get(name)


def host_of(url: str) -> str | None:
    url = url.strip()
    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://", url):
        host = urlparse(url).hostname
        return host.lower() if host else None
    m = re.match(r"^(?:[^@/\s]+@)?([^:/\s]+):", url)  # git@host:owner/repo
    return m.group(1).lower() if m else None


def view(rt: Runtime, pr: str) -> dict:
    rc, out, err = rt.run(["gh", "pr", "view", pr, "--json", PR_FIELDS])
    if rc != 0:
        raise Block("GH_ERROR", err.strip())
    try:
        data = json.loads(out)
    except json.JSONDecodeError as exc:
        raise Block("GH_ERROR", f"gh pr view 출력 해석 실패: {exc}") from exc
    if not isinstance(data, dict):
        raise Block("GH_ERROR", "gh pr view 출력이 객체가 아니다")
    return data


def check_host(rt: Runtime, pr: str) -> dict:
    """호스트 3원 대조. 하나라도 조회 실패·불일치면 HOST."""
    hosts: list[str | None] = []
    gh_host = rt.env("GH_HOST")
    if gh_host is not None:
        hosts.append(gh_host.strip().lower())
    rc, out, _ = rt.run(["git", "remote", "get-url", "origin"])
    hosts.append(host_of(out) if rc == 0 else None)
    if any(h != ALLOWED_HOST for h in hosts):
        raise Block("HOST", f"hosts={hosts}")
    try:
        info = view(rt, pr)
    except Block as exc:
        raise Block("HOST", f"PR 조회 실패: {exc.detail}") from exc
    if host_of(str(info.get("url", ""))) != ALLOWED_HOST:
        raise Block("HOST", f"pr url={info.get('url')}")
    return info


def settle_mergeable(rt: Runtime, pr: str, info: dict) -> dict:
    for _ in range(UNKNOWN_RETRIES):
        if info.get("mergeable") != "UNKNOWN":
            break
        rt.sleep(UNKNOWN_INTERVAL)
        info = view(rt, pr)
    state = info.get("mergeable")
    if state == "CONFLICTING":
        raise Block("CONFLICT")
    if state != "MERGEABLE":
        raise Block("MERGEABLE_UNKNOWN", f"mergeable={state}")
    return info


def get_checks(rt: Runtime, pr: str) -> list[dict]:
    rc, out, err = rt.run(["gh", "pr", "checks", pr, "--json", "name,bucket"])
    try:
        data = json.loads(out) if out.strip() else None
    except json.JSONDecodeError:
        data = None
    if isinstance(data, list):  # 미종결이면 종료 코드가 0 이 아니어도 JSON 은 나온다
        return data
    if "no checks reported" in err.lower():
        return []
    raise Block("GH_ERROR", err.strip() or f"gh pr checks rc={rc}")


def has_workflows(rt: Runtime, repo_path: str, ref: str) -> bool:
    rc, out, err = rt.run(["gh", "api", f"repos/{repo_path}/contents/.github/workflows?ref={ref}"])
    if rc != 0:
        if "404" in err or "Not Found" in err:
            return False
        raise Block("GH_ERROR", err.strip())
    try:
        entries = json.loads(out)
    except json.JSONDecodeError as exc:
        raise Block("GH_ERROR", f"workflows 조회 해석 실패: {exc}") from exc
    return any(str(e.get("name", "")).endswith((".yml", ".yaml")) for e in entries if isinstance(e, dict))


def wait_ci(rt: Runtime, pr: str, info: dict, deadline: float) -> None:
    started = rt.now()
    workflows: bool | None = None
    while True:
        checks = get_checks(rt, pr)
        if checks:
            buckets = [c.get("bucket") for c in checks]
            if "pending" not in buckets:
                bad = [c.get("name") for c in checks if c.get("bucket") not in ("pass", "skipping")]
                if bad:
                    raise Block("CI_FAIL", f"checks={bad}")
                return
        else:
            if workflows is None:
                repo_path = "/".join(urlparse(info["url"]).path.strip("/").split("/")[:2])
                workflows = has_workflows(rt, repo_path, info["baseRefName"]) or has_workflows(
                    rt, repo_path, info["headRefOid"]
                )
            if not workflows:
                return  # CI 없음 = 통과
            if rt.now() - started >= CHECK_REGISTER_GRACE:
                raise Block("CI_NO_CHECKS")
        if rt.now() + CI_INTERVAL > deadline:
            raise Block("CI_TIMEOUT")
        rt.sleep(CI_INTERVAL)


def guard(rt: Runtime, pr: str, base: str, do_merge: bool, timeout: float) -> str:
    deadline = rt.now() + timeout
    info = check_host(rt, pr)
    if info.get("state") != "OPEN" or info.get("isDraft"):
        raise Block("STATE", f"state={info.get('state')} draft={info.get('isDraft')}")
    if info.get("baseRefName") != base:
        raise Block("BASE", f"base={info.get('baseRefName')} expected={base}")
    sha = info.get("headRefOid")
    info = settle_mergeable(rt, pr, info)
    wait_ci(rt, pr, info, deadline)

    info = view(rt, pr)  # CI 대기 동안 바뀐 것이 없는지 재확인
    if info.get("state") != "OPEN" or info.get("isDraft"):
        raise Block("STATE", f"state={info.get('state')}")
    if info.get("baseRefName") != base:
        raise Block("BASE", f"base={info.get('baseRefName')} expected={base}")
    if info.get("headRefOid") != sha:
        raise Block("HEAD_MOVED")
    settle_mergeable(rt, pr, info)

    if not do_merge:
        return "GUARD: PASS"
    rc, out, err = rt.run(
        ["gh", "pr", "merge", pr, "--merge", "--delete-branch", "--match-head-commit", sha]
    )
    if rc != 0:
        # 머지는 됐는데 로컬 브랜치 정리만 실패한 경우를 가려낸다
        try:
            merged = view(rt, pr).get("state") == "MERGED"
        except Block:
            merged = False
        if not merged:
            raise Block("MERGE_FAILED", (err or out).strip())
        print(f"머지 완료, 후처리 경고: {(err or out).strip()[:300]}")
    return "GUARD: MERGED"


def run(rt: Runtime, pr: str, base: str, do_merge: bool, timeout: float) -> int:
    try:
        print(guard(rt, pr, base, do_merge, timeout))
        return 0
    except Block as exc:
        if exc.detail:
            print(exc.detail[:500])
        print(f"GUARD: BLOCK — {exc.code}")
        return 1
    except Exception as exc:  # gh 미설치·예상 밖 응답도 차단으로 끝낸다
        print(f"{type(exc).__name__}: {exc}"[:500])
        print("GUARD: BLOCK — GH_ERROR")
        return 1


class FakeRuntime(Runtime):
    """self-test 용. 명령 접두 → 응답 목록(마지막 응답은 반복)."""

    def __init__(self, origin: str = "https://github.com/o/r.git", env: dict | None = None, **over) -> None:
        self.clock = 0.0
        self.calls: list[list[str]] = []
        self.envs = env or {}
        pr = {"url": "https://github.com/o/r/pull/7", "state": "OPEN", "isDraft": False,
              "baseRefName": "main", "headRefOid": "abc", "mergeable": "MERGEABLE"}
        self.table: dict[str, list] = {
            "git remote": [(0, origin + "\n", "")],
            "gh pr view": [pr],
            "gh pr checks": [[{"name": "ci", "bucket": "pass"}]],
            "gh api": [(1, "", "gh: Not Found (HTTP 404)")],
            "gh pr merge": [(0, "", "")],
        }
        self.table.update(over)

    def run(self, cmd: list[str]) -> tuple[int, str, str]:
        self.calls.append(cmd)
        key = next(k for k in self.table if " ".join(cmd).startswith(k))
        queue = self.table[key]
        item = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(item, tuple):
            return item
        return 0, json.dumps(item), ""

    def sleep(self, seconds: float) -> None:
        self.clock += seconds

    def now(self) -> float:
        return self.clock

    def env(self, name: str) -> str | None:
        return self.envs.get(name)

    def merged(self) -> list[list[str]]:
        return [c for c in self.calls if c[:3] == ["gh", "pr", "merge"]]


def self_test() -> None:
    import contextlib
    import io

    def result(rt: FakeRuntime, do_merge: bool = True, timeout: float = DEFAULT_TIMEOUT) -> str:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            run(rt, "7", "main", do_merge, timeout)
        return buf.getvalue().strip().splitlines()[-1]

    def pr(**kw) -> dict:
        base = {"url": "https://github.com/o/r/pull/7", "state": "OPEN", "isDraft": False,
                "baseRefName": "main", "headRefOid": "abc", "mergeable": "MERGEABLE"}
        base.update(kw)
        return base

    def blocked(rt: FakeRuntime, code: str, **kw) -> None:
        got = result(rt, **kw)
        assert got == f"GUARD: BLOCK — {code}", (code, got)
        assert not rt.merged(), f"{code}: 차단 시 머지를 호출하면 안 된다"

    assert host_of("https://user@github.com/o/r.git") == "github.com"
    assert host_of("git@github.com:o/r.git") == "github.com"
    assert host_of("ssh://git@github.com/o/r.git") == "github.com"
    assert host_of("https://github.com.evil.com/o/r") == "github.com.evil.com"
    assert host_of("not a url") is None

    # 정상 — github.com 3가지 origin 형식
    for origin in ("https://github.com/o/r.git", "https://user@github.com/o/r.git",
                   "git@github.com:o/r.git", "ssh://git@github.com/o/r.git"):
        rt = FakeRuntime(origin=origin)
        assert result(rt) == "GUARD: MERGED", origin
        assert rt.merged() == [["gh", "pr", "merge", "7", "--merge", "--delete-branch",
                                "--match-head-commit", "abc"]], rt.merged()
    rt = FakeRuntime(env={"GH_HOST": "github.com"})
    assert result(rt) == "GUARD: MERGED"
    rt = FakeRuntime()
    assert result(rt, do_merge=False) == "GUARD: PASS" and not rt.merged()

    # 호스트
    for origin in ("https://git.corp.example/o/r.git", "https://github.com.evil.com/o/r.git",
                   "git@mygithub.com:o/r.git", "github.com-work:o/r.git"):
        blocked(FakeRuntime(origin=origin), "HOST")
    blocked(FakeRuntime(env={"GH_HOST": "git.corp.example"}), "HOST")
    blocked(FakeRuntime(**{"git remote": [(1, "", "no remote")]}), "HOST")
    blocked(FakeRuntime(**{"gh pr view": [(1, "", "auth error")]}), "HOST")
    blocked(FakeRuntime(**{"gh pr view": [pr(url="https://git.corp.example/o/r/pull/7")]}), "HOST")
    rt = FakeRuntime(origin="https://git.corp.example/o/r.git")
    blocked(rt, "HOST", do_merge=False)
    assert not any(c[:3] == ["gh", "pr", "checks"] for c in rt.calls), "HOST 차단은 CI 를 기다리지 않는다"

    # PR 상태 · base · mergeable
    blocked(FakeRuntime(**{"gh pr view": [pr(isDraft=True)]}), "STATE")
    blocked(FakeRuntime(**{"gh pr view": [pr(state="CLOSED")]}), "STATE")
    blocked(FakeRuntime(**{"gh pr view": [pr(baseRefName="develop")]}), "BASE")
    blocked(FakeRuntime(**{"gh pr view": [pr(mergeable="CONFLICTING")]}), "CONFLICT")
    rt = FakeRuntime(**{"gh pr view": [pr(mergeable="UNKNOWN")]})
    blocked(rt, "MERGEABLE_UNKNOWN")
    assert rt.clock == UNKNOWN_RETRIES * UNKNOWN_INTERVAL, rt.clock
    rt = FakeRuntime(**{"gh pr view": [pr(mergeable="UNKNOWN"), pr(mergeable="UNKNOWN"), pr()]})
    assert result(rt) == "GUARD: MERGED"

    # CI
    blocked(FakeRuntime(**{"gh pr checks": [[{"name": "a", "bucket": "pass"}, {"name": "b", "bucket": "fail"}]]}),
            "CI_FAIL")
    blocked(FakeRuntime(**{"gh pr checks": [[{"name": "a", "bucket": "cancel"}]]}), "CI_FAIL")
    rt = FakeRuntime(**{"gh pr checks": [[{"name": "a", "bucket": "pass"}, {"name": "b", "bucket": "skipping"}]]})
    assert result(rt) == "GUARD: MERGED"
    pending = (8, json.dumps([{"name": "a", "bucket": "pending"}]), "")
    rt = FakeRuntime(**{"gh pr checks": [pending]})
    blocked(rt, "CI_TIMEOUT")
    assert rt.clock <= DEFAULT_TIMEOUT, rt.clock
    rt = FakeRuntime(**{"gh pr checks": [pending, pending, [{"name": "a", "bucket": "pass"}]]})
    assert result(rt) == "GUARD: MERGED" and rt.clock == 2 * CI_INTERVAL
    blocked(FakeRuntime(**{"gh pr checks": [(1, "", "HTTP 502")]}), "GH_ERROR")

    none = (1, "", "no checks reported on the 'feat/x' branch")
    wf = (0, json.dumps([{"name": "ci.yml"}]), "")
    rt = FakeRuntime(**{"gh pr checks": [none]})  # 0건 + 워크플로우 없음
    assert result(rt) == "GUARD: MERGED" and rt.clock == 0
    rt = FakeRuntime(**{"gh pr checks": [none], "gh api": [wf]})  # 0건 지속 + 워크플로우 있음
    blocked(rt, "CI_NO_CHECKS")
    assert rt.clock == CHECK_REGISTER_GRACE, rt.clock
    rt = FakeRuntime(**{"gh pr checks": [none, none, [{"name": "a", "bucket": "pass"}]], "gh api": [wf]})
    assert result(rt) == "GUARD: MERGED"  # 0건 → 대기 중 등장
    rt = FakeRuntime(**{"gh pr checks": [none],  # base 에는 없고 head 에만 워크플로우
                        "gh api": [(1, "", "gh: Not Found (HTTP 404)"), wf]})
    blocked(rt, "CI_NO_CHECKS")
    blocked(FakeRuntime(**{"gh pr checks": [none], "gh api": [(1, "", "HTTP 500")]}), "GH_ERROR")

    # CI 뒤 재확인 · 머지 실패
    blocked(FakeRuntime(**{"gh pr view": [pr(), pr(headRefOid="def")]}), "HEAD_MOVED")
    blocked(FakeRuntime(**{"gh pr view": [pr(), pr(state="MERGED")]}), "STATE")
    blocked(FakeRuntime(**{"gh pr view": [pr(), pr(mergeable="CONFLICTING")]}), "CONFLICT")
    blocked(FakeRuntime(**{"gh pr view": [pr(), pr(baseRefName="develop")]}), "BASE")
    rt = FakeRuntime(**{"gh pr merge": [(1, "", "Head branch was modified")]})
    assert result(rt) == "GUARD: BLOCK — MERGE_FAILED"
    rt = FakeRuntime(**{"gh pr view": [pr(), pr(), pr(state="MERGED")],  # 머지 성공 + 로컬 정리 실패
                        "gh pr merge": [(1, "", "failed to delete local branch")]})
    assert result(rt) == "GUARD: MERGED"

    # 예상 밖 응답·예외도 GUARD 줄로 끝난다
    assert result(FakeRuntime(**{"gh pr view": [pr(), (0, "null", "")]})) == "GUARD: BLOCK — GH_ERROR"

    class NoGh(FakeRuntime):
        def run(self, cmd):
            if cmd[0] == "gh":
                raise FileNotFoundError("gh")
            return super().run(cmd)

    assert result(NoGh()) == "GUARD: BLOCK — GH_ERROR"
    print("self-test OK")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", choices=["merge", "check"])
    parser.add_argument("pr", nargs="?", help="PR 번호 또는 URL")
    parser.add_argument("--base", help="기대하는 base 브랜치 (rp-ship PR base 감지 결과)")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT,
                        help=f"CI 대기 기한(초). 기본 {DEFAULT_TIMEOUT}")
    parser.add_argument("--self-test", action="store_true", help="내장 픽스처 검사 실행")
    args = parser.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    if not (args.command and args.pr and args.base):
        parser.error("command · pr · --base 는 필수다")
    return run(Runtime(), args.pr, args.base, args.command == "merge", args.timeout)


if __name__ == "__main__":
    sys.exit(main())
