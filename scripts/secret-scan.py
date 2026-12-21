#!/usr/bin/env python3
"""푸시 전 민감 정보 스캔 (rp-ship 커밋 직전 · 매 푸시 직전 실행).

대상: <base>...HEAD 추가 줄 + <base>..HEAD 커밋 메시지 + 작업 트리(스테이지·미스테이지) 추가 줄.
미추적 파일은 보지 않는다 (커밋하려면 스테이지되고, 그때 잡힌다).

종료 코드: 0 = 히트 없음 / 1 = 히트 / 2 = 오류. 1·2 모두 차단으로 취급한다.

오탐 제외: 대상 레포 루트의 .secret-scan-allow (줄당 정규식 1개, # 주석).
allow 는 일반 패턴에만 적용되고 고정 형식 패턴(키·토큰)은 끌 수 없다.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ALLOW_FILE = ".secret-scan-allow"

# 고정 형식 — allow 적용 불가
FIXED = [
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("github-token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,})")),
    ("aws-access-key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("age-secret-key", re.compile(r"AGE-SECRET-KEY-1[0-9A-Z]{20,}")),
]

ASSIGN = re.compile(r"(?i)(?:password|passwd|api[_-]?key|secret|token)[\w-]*[\"']?\s*[:=]\s*")
QUOTED = re.compile(r"""^(["'])([^"'\s]{8,})\1""")
BARE = re.compile(r"^([^\s,;\"'`|)\]}]{8,})")
EMAIL = re.compile(r"([A-Za-z0-9._%+-]+)@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})")
AGE_PUB = re.compile(r"\bage1[a-z0-9]{50,}")
HOME = re.compile(r"/(?:Users|home)/([a-z][a-z0-9._-]*)")
HOME_DASH = re.compile(r"-Users-[a-z][a-z0-9]*-")

PLACEHOLDER = re.compile(r"^\$|\$\{|^<|^\*+$|^x+$|os\.environ|process\.env|getenv|^%|^\{\{", re.I)
GENERIC_HOMES = {"runner", "user", "username", "ubuntu", "node", "app", "shared", "name", "you"}
BARE_VALUE_SUFFIXES = {
    ".env", ".yml", ".yaml", ".md", ".txt", ".properties", ".conf", ".ini", ".toml", ".cfg", ".json", ".sh",
    ".tfvars", "",
}
IMAGE_TLDS = {"png", "jpg", "jpeg", "gif", "svg", "webp"}
DIFF_OPTS = ("--no-color", "--no-ext-diff", "--no-textconv", "--unified=0", "--src-prefix=a/", "--dst-prefix=b/")


def bare_values_apply(path: str) -> bool:
    name = Path(path).name.lower()
    return name.startswith(".env") or Path(name).suffix in BARE_VALUE_SUFFIXES


class ScanError(Exception):
    pass


def git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-c", "core.quotepath=off", *args],
        cwd=repo, text=True, capture_output=True, errors="replace", check=False,
    )
    if proc.returncode != 0:
        raise ScanError(f"git {' '.join(args[:3])} 실패: {proc.stderr.strip()[:200]}")
    return proc.stdout


def mask(value: str) -> str:
    return value[:4] + "…"


def find_general(path: str, text: str) -> list[tuple[str, str]]:
    hits: list[tuple[str, str]] = []
    for m in ASSIGN.finditer(text):
        raw = text[m.end():]
        q = QUOTED.match(raw)
        value = q.group(2) if q else None
        if value is None and bare_values_apply(path):
            b = BARE.match(raw)
            if b and re.search(r"[0-9]", b.group(1)) and re.search(r"[A-Za-z]", b.group(1)):
                value = b.group(1)
        if value and not PLACEHOLDER.search(value):
            hits.append(("credential-assignment", value))
    for em in EMAIL.finditer(text):
        local, domain = em.group(1).lower(), em.group(2).lower()
        if local == "git" or "noreply" in local or "no-reply" in local:
            continue
        if text[max(0, em.start() - 3):em.start()] == "://":  # URL 의 userinfo (https://user@host/…)
            continue
        if "noreply" in domain or domain.startswith("example.") or domain.endswith(".example"):
            continue
        if domain.rsplit(".", 1)[-1] in IMAGE_TLDS:  # logo@2x.png
            continue
        hits.append(("email", em.group(0)))
    for am in AGE_PUB.finditer(text):
        hits.append(("age-public-key", am.group(0)))
    for hm in HOME.finditer(text):
        if hm.group(1) not in GENERIC_HOMES:
            hits.append(("home-path", hm.group(0)))
    for dm in HOME_DASH.finditer(text):
        hits.append(("home-path", dm.group(0)))
    return hits


def load_allow(repo: Path) -> list[re.Pattern[str]]:
    path = repo / ALLOW_FILE
    if not path.is_file():
        return []
    rules = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            rx = re.compile(line)
        except re.error as exc:
            raise ScanError(f"{ALLOW_FILE}:{n} 정규식 오류: {exc}") from exc
        if rx.search("") or all(rx.search(probe) for probe in ("a", "0", "/", " ")):
            raise ScanError(f"{ALLOW_FILE}:{n} 빈 문자열·임의 줄에 맞는 항목은 허용하지 않는다")
        rules.append(rx)
    return rules


def allow_changes(repo: Path, base: str) -> list[str]:
    """allow 파일이 base 와 다르면(미추적 포함) 유효 항목 전체를 알린다."""
    path = repo / ALLOW_FILE
    if not path.is_file():
        return []
    current = path.read_text(encoding="utf-8")
    proc = subprocess.run(["git", "show", f"{base}:{ALLOW_FILE}"], cwd=repo, text=True,
                          capture_output=True, errors="replace", check=False)
    if proc.returncode == 0 and proc.stdout == current:
        return []
    entries = [ln.strip() for ln in current.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    return [f"allow 파일이 base 와 다름 — 유효 항목: {e}" for e in entries]


def added_lines(diff: str):
    """diff 텍스트에서 (path, line_no, text) 추가 줄을 낸다."""
    path, line_no, in_hunk = "", 0, False
    for raw in diff.splitlines():
        if raw.startswith("diff --git "):
            in_hunk = False
            continue
        if not in_hunk and raw.startswith("+++ "):
            path = (raw[6:] if raw.startswith("+++ b/") else raw[4:]).rstrip("\t")
            continue
        if raw.startswith("@@"):
            m = re.match(r"@@ -\S+ \+(\d+)", raw)
            line_no = int(m.group(1)) if m else 0
            in_hunk = True
            continue
        if not in_hunk:
            continue
        if raw.startswith("+"):
            yield path, line_no, raw[1:]
            line_no += 1
        elif not raw.startswith("-") and not raw.startswith("\\"):
            line_no += 1


def scan(repo: Path, base: str) -> tuple[list[str], list[str]]:
    """(히트 줄 목록, 안내 줄 목록) 을 돌려준다. 오류는 ScanError."""
    repo = Path(git(repo, "rev-parse", "--show-toplevel").strip())
    git(repo, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}")
    allow = load_allow(repo)

    sources: list[tuple[str, int, str]] = []
    seen: set[tuple[str, int, str]] = set()
    for diff_args in (("diff", *DIFF_OPTS, f"{base}...HEAD"), ("diff", *DIFF_OPTS, "HEAD")):
        for item in added_lines(git(repo, *diff_args)):
            if item not in seen:
                seen.add(item)
                sources.append(item)
    for entry in git(repo, "log", "--format=%h%x00%B%x01", f"{base}..HEAD").split("\x01"):
        if "\x00" not in entry:
            continue
        sha, body = entry.strip("\n").split("\x00", 1)
        for n, text in enumerate(body.splitlines(), 1):
            sources.append((f"commit {sha} message", n, text))

    hits: list[str] = []
    notes: list[str] = allow_changes(repo, base)
    suppressed = 0
    for path, line_no, text in sources:
        for name, rx in FIXED:
            for m in rx.finditer(text):
                hits.append(f"{path}:{line_no} {name} {mask(m.group(0))}")
        general = find_general(path, text)
        if general and any(rx.search(text) for rx in allow):
            suppressed += len(general)
            continue
        for name, value in general:
            hits.append(f"{path}:{line_no} {name} {mask(value)}")
    if suppressed:
        notes.append(f"allow 로 제외된 히트: {suppressed}건")
    return hits, notes


def run(repo: Path, base: str) -> int:
    try:
        hits, notes = scan(repo, base)
    except ScanError as exc:
        print(f"SCAN: ERROR — {exc}")
        return 2
    for line in notes + hits:
        print(line)
    if hits:
        print(f"SCAN: BLOCK — {len(hits)}건")
        return 1
    print("SCAN: PASS")
    return 0


def self_test() -> None:
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    ident = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]

    def g(repo: Path, *args: str) -> None:
        subprocess.run(["git", *ident, *args], cwd=repo, env=env, check=True, capture_output=True)

    # 양성 문자열은 실행 시 조립한다 (이 파일 자체가 스캔에 걸리지 않게)
    kw = "pass" + "word"
    samples = {
        "private-key": "-----BEGIN RSA " + "PRIVATE KEY-----",
        "github-token": "gh" + "p_" + "a" * 36,
        "aws-access-key": "AK" + "IA" + "A" * 16,
        FIXED[3][0]: "AGE-SEC" + "RET-KEY-1" + "Q" * 30,
        "credential-assignment": kw + ' = "hunter2hunter2"',
        "email": "dev" + "@" + "corp-mail.io",
        "age-public-key": "age" + "1" + "q" * 58,
        "home-path": "/Us" + "ers/" + "alice/x",
    }
    dash_home = "-Us" + "ers-" + "alice-proj"
    negatives = [
        kw + " = $DB_PASSWORD",
        kw + ' = "${DB_PASSWORD}"',
        kw + ' = os.environ["DB"]',
        "tok" + "en: <your-token>",
        "max_tok" + "ens: 4096",
        "noreply@anthropic.com",
        "git@github.com:o/r.git",
        "https://someone@github.com/o/r.git",
        "/Us" + "ers/<name>/x",
        "/ho" + "me/runner/work",
    ]

    with tempfile.TemporaryDirectory() as tmp_name:
        repo = Path(tmp_name).resolve()
        os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        g(repo, "init", "-q", "-b", "main")
        (repo / "a.md").write_text("base\n", encoding="utf-8")
        (repo / "gone.md").write_text(samples["email"] + "\n", encoding="utf-8")
        g(repo, "add", "-A")
        g(repo, "commit", "-q", "-m", "base")
        g(repo, "branch", "base")
        g(repo, "checkout", "-q", "-b", "feat")

        def names(hits: list[str]) -> list[str]:
            return [h.split(" ")[-2] for h in hits]

        # 깨끗한 상태 + 음성 + 삭제 줄
        (repo / "neg.md").write_text("\n".join(negatives) + "\n", encoding="utf-8")
        (repo / "gone.md").unlink()
        g(repo, "add", "-A")
        g(repo, "commit", "-q", "-m", "negatives")
        hits, _ = scan(repo, "base")
        assert hits == [], hits
        assert run(repo, "base") == 0

        # 패턴별 양성 — 커밋분
        (repo / "pos.md").write_text("\n".join(samples.values()) + "\n" + dash_home + "\n", encoding="utf-8")
        g(repo, "add", "-A")
        g(repo, "commit", "-q", "-m", "positives")
        hits, _ = scan(repo, "base")
        assert sorted(set(names(hits))) == sorted(samples), hits
        assert names(hits).count("home-path") == 2, hits
        assert any(h.startswith("pos.md:1 ") for h in hits), hits
        assert not any(samples["github-token"] in h for h in hits), "값이 마스킹되어야 한다"
        assert run(repo, "base") == 1

        # allow: 일반 패턴만 제외, 고정 형식은 유지
        (repo / ALLOW_FILE).write_text("# c\ncorp-mail\\.io\nalice\nhunter2\nage1q\n", encoding="utf-8")
        hits, notes = scan(repo, "base")
        assert sorted(set(names(hits))) == sorted(n for n, _ in FIXED), hits
        assert any("allow 로 제외된 히트" in n for n in notes), notes
        assert sum("유효 항목" in n for n in notes) == 4, notes  # 미추적 allow 도 전체 통지
        for wide in (".*", ".", "\\S|\\s"):
            (repo / ALLOW_FILE).write_text(wide + "\n", encoding="utf-8")
            assert run(repo, "base") == 2, wide
        (repo / ALLOW_FILE).unlink()

        # 스테이지 · 미스테이지 · 커밋 메시지 · 미추적
        g(repo, "checkout", "-q", "-b", "feat2", "base")
        (repo / "a.md").write_text("base\n" + samples["email"] + "\n", encoding="utf-8")
        hits, _ = scan(repo, "base")
        assert names(hits) == ["email"] and hits[0].startswith("a.md:2 "), hits  # 미스테이지
        g(repo, "add", "a.md")
        assert names(scan(repo, "base")[0]) == ["email"]  # 스테이지
        g(repo, "checkout", "-q", "HEAD", "--", "a.md")
        (repo / "untracked.md").write_text(samples["email"] + "\n", encoding="utf-8")
        assert scan(repo, "base")[0] == []  # 미추적은 대상 아님
        (repo / "untracked.md").unlink()
        g(repo, "commit", "-q", "--allow-empty", "-m", "fix\n\nby " + samples["email"])
        hits, _ = scan(repo, "base")
        assert names(hits) == ["email"] and "message" in hits[0], hits  # 커밋 메시지

        # 줄 안의 두 번째 대입 · .env 변형 · 공백 경로 · 외부 diff 설정
        g(repo, "checkout", "-q", "-b", "feat3", "base")
        (repo / "c.yml").write_text("max_tok" + "ens: 4096, " + kw + ': "realSecret123"\n', encoding="utf-8")
        (repo / ".env.local").write_text("API_" + "KEY=abc12345xyz9\n", encoding="utf-8")
        (repo / "my file.md").write_text("tok" + "en: abc12345xyz9\n", encoding="utf-8")
        (repo / "img.md").write_text("./logo@2x.png\n", encoding="utf-8")
        g(repo, "add", "-A")
        g(repo, "config", "diff.external", "true")
        g(repo, "config", "diff.mnemonicPrefix", "true")
        hits, _ = scan(repo, "base")
        assert sorted(h.split(" credential")[0] for h in hits) == [".env.local:1", "c.yml:1", "my file.md:1"], hits

        # base ref 부재
        assert run(repo, "no-such-ref") == 2
    print("self-test OK")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", help="비교 기준 ref (예: origin/main). 스캔 전 git fetch 권장")
    parser.add_argument("--self-test", action="store_true", help="내장 픽스처 검사 실행")
    args = parser.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    if not args.base:
        print("SCAN: ERROR — --base 는 필수다")
        return 2
    return run(Path.cwd(), args.base)


if __name__ == "__main__":
    sys.exit(main())
