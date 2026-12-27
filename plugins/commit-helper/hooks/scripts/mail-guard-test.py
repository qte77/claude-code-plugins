#!/usr/bin/env python3
"""Tests for mail-guard.py, run as Claude Code runs it. Usage: python3 mail-guard-test.py"""

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

GUARD = Path(__file__).with_name("mail-guard.py")
BAD = "jane" + "@" + "corp-mail.test.de"
OK = "1+jane@users.noreply.github.com"
ENV = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_AUTHOR", "GIT_COMMITTER", "MAIL_GUARD"))}
ENV |= {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}  # same result on every machine


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=ENV)


def run(command, cwd, raw=None):
    payload = raw or json.dumps({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)})
    p = subprocess.run([sys.executable, "-I", str(GUARD)], input=payload, capture_output=True, text=True, env=ENV)
    assert p.returncode == 0, p.stderr
    assert BAD not in p.stdout + p.stderr, "address printed"
    return json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"] if p.stdout else "pass"


with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    good, bad, ahead = t / "good", t / "bad", t / "ahead"
    for repo, mail in ((good, OK), (bad, BAD), (ahead, BAD)):
        repo.mkdir()
        git(repo, "init", "-q")
        git(repo, "config", "user.name", "j")
        git(repo, "config", "user.email", mail)
        git(repo, "config", "commit.gpgsign", "false")
        git(repo, "commit", "-q", "--allow-empty", "-m", "x")
    git(ahead, "config", "user.email", OK)
    (t / "bad.txt").write_text(f"Co-authored-by: J <{BAD}>")
    (t / "ok.txt").write_text("Co-Authored-By: Claude <noreply@anthropic.com>")
    # A remote that already has a private commit; a stale private branch beside a clean one.
    subprocess.run(["git", "init", "-q", "--bare", str(t / "remote")], check=True, env=ENV)
    old = t / "old"
    git(t, "clone", "-q", str(bad), str(old))
    git(old, "remote", "set-url", "origin", str(t / "remote"))
    git(old, "push", "-q", "origin", "HEAD:main")
    git(old, "fetch", "-q", "origin")
    for key, value in (("user.name", "j"), ("user.email", BAD), ("commit.gpgsign", "false")):
        git(old, "config", key, value)
    git(old, "checkout", "-q", "-b", "stale")
    git(old, "commit", "-q", "--allow-empty", "-m", "private")
    git(old, "config", "user.email", OK)
    git(old, "checkout", "-q", "-b", "clean", "origin/main")
    git(old, "commit", "-q", "--allow-empty", "-m", "clean")
    # Private address only as committer, only in a tagged commit, and in the directory name.
    committer, tagged, named = t / "committer", t / "tagged", t / BAD
    for repo in (committer, tagged):
        git(t, "clone", "-q", str(good), str(repo))
        for key, value in (("user.name", "j"), ("user.email", OK), ("commit.gpgsign", "false")):
            git(repo, "config", key, value)
    git(committer, "config", "committer.email", BAD)
    git(tagged, "checkout", "-q", "--detach")
    git(tagged, "commit", "-q", "--allow-empty", "-m", BAD)
    git(tagged, "tag", "t1")
    git(tagged, "checkout", "-q", "-")
    git(t, "clone", "-q", str(bad), str(named))
    git(named, "config", "user.email", BAD)
    # Private address as the name, with a clean email address.
    label = t / "label"
    git(t, "clone", "-q", str(good), str(label))
    for key, value in (("user.name", BAD), ("user.email", OK), ("commit.gpgsign", "false")):
        git(label, "config", key, value)
    git(label, "commit", "-q", "--allow-empty", "-m", "x")
    cases = [
        ("git commit -m x", label, "deny"),
        ("git push", label, "deny"),
        ("git \\\n  commit -m x", bad, "deny"),
        ("git push \\\n  origin stale", old, "deny"),
        ("git push origin +stale", old, "deny"),
        ("git commit -m x", named, "deny"),
        ("git commit -m x", committer, "deny"),
        ("git -c user.name=j commit -m x", named, "deny"),  # no name in the config
        ("git push --tags", tagged, "deny"),
        ("git push", tagged, "pass"),
        (f"cd {bad}\ngit commit -m x", good, "deny"),
        (f"cd {t} && git -C good commit -F ../bad.txt", good, "deny"),
        (f"gh api x?mail={BAD.replace('@', '%40')}", good, "deny"),
        (f"gh pr edit 1 --body {BAD.upper()}", good, "deny"),
        ("gh pr edit 1 --body jane@github.com", good, "deny"),
        ("gh pr edit 1 --body github-actions@github.com", good, "pass"),
        ("/usr/bin/git commit -m x", bad, "deny"),
        ("git push", old, "pass"),
        ("git push -u origin clean", old, "pass"),
        ("git push origin stale", old, "deny"),
        ("git push origin stale:refs/heads/x", old, "deny"),
        ("git push --all origin", old, "deny"),
        (f"git -C {good} log && git commit -m x", bad, "deny"),
        (f"git -C {good} status; git push origin main", ahead, "deny"),
        (f"(cd {bad} && git commit -m x)", good, "deny"),
        (f"cd {t} && git -C bad commit -m 'a; b'", good, "deny"),
        ("ls", bad, "pass"),
        (f"grep {BAD} notes.txt", bad, "pass"),
        ("git status && git log --oneline", bad, "pass"),
        ("git commit -m x", good, "pass"),
        ("git commit -m x", bad, "deny"),
        (f"cd {bad} && git commit -m x", good, "deny"),
        (f"cd {good} && git commit -m x", bad, "pass"),
        (f"git -C {bad} commit -m x", good, "deny"),
        (f'git commit --author="J <{BAD}>" -m x', good, "deny"),
        (f"git -c user.email={BAD} commit -m x", good, "deny"),
        (f"git commit -F {t}/bad.txt", good, "deny"),
        (f"git commit -F {t}/ok.txt", good, "pass"),
        ("git commit -m 'Co-Authored-By: Claude <noreply@anthropic.com>'", good, "pass"),
        ("env -u GH_TOKEN git push -q origin main", ahead, "deny"),
        ("git push origin main", good, "pass"),
        ("git clone git@github.com:o/r.git && git push", good, "pass"),
        (f"gh pr create --body 'mail {BAD}'", good, "deny"),
        (f"env -u GH_TOKEN gh pr edit 1 --body-file {t}/bad.txt", good, "deny"),
        (f"gh api x -F body=@{t}/bad.txt", good, "deny"),
        (f"gh pr edit 1 --body-file {t}/ok.txt", good, "pass"),
        ("gh pr list", bad, "pass"),
    ]
    failed = [(c.replace(BAD, "<mail>"), want, got) for c, d, want in cases if (got := run(c, d)) != want]
    if run("", t, raw="not json") != "ask":
        failed.append(("broken input", "ask", "other"))
    if run("MAIL_GUARD=off git commit -m x", bad) != "deny":
        failed.append(("switch inside the command", "deny", "other"))
    ENV["MAIL_GUARD"] = "off"
    if run("git commit -m x", bad) != "pass":
        failed.append(("switched off", "pass", "other"))
    del ENV["MAIL_GUARD"]
    start = time.monotonic()
    run("printf " + "a(b);c&d|e/" * 6000, t)
    if time.monotonic() - start > 3:
        failed.append(("long command", "under 3 s", "slow"))
    for f in failed:
        print("FAIL", f)
    print(f"{len(cases) + 4 - len(failed)} of {len(cases) + 4} passed")
    sys.exit(bool(failed))
