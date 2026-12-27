#!/usr/bin/env python3
"""PreToolUse guard for Bash: stop git commit, git push and gh calls that carry a private email address.

Denies when a non-noreply address is in the command text, in a file passed as message or body, in the git
identity a commit would use, or in the commits a push would send. It never allows on its own and never
prints the address. It is a second layer, not a boundary: scripts, aliases and commits made on GitHub's
side are not seen, nor are text read by the shell ($(cat f), < f), directories in variables, tagger addresses
or a push to a second remote of commits the first already has; a cd inside ( ) counts for the rest of the
command. Unpushed commits by other people with their own address are denied too: the owner decides on those.
The contact-data check in pull requests covers what goes through one.
MAIL_GUARD=off in the environment of Claude Code (settings.json, env) switches it off.
Tests: mail-guard-test.py next to this file.
"""

import json
import os
import re
import shlex
import subprocess
import sys

EMAIL = re.compile(r"(?<![\w.+\[\]-])[\w.+\[\]-]{1,64}@(?:[\w-]{1,63}\.){1,8}[A-Za-z]{2,24}")
# Placeholders, bots, GitHub's private-address domain, SSH URLs, file names.
ALLOWED = re.compile(
    r"(?:.*@(?:.+\.)?example\.(?:com|org|net)|(?:.*\+)?no-?reply@.+|.+@users\.noreply\.github\.com"
    r"|(?:support|action|github-actions)@github\.com|.+@qte77\.gha|git@.+|.+\.(?:png|jpe?g|svg|gif|webp|js|css|json|tgz|zip))",
    re.IGNORECASE,
)
_CMD = r"(?:^|[\s;&|(`])(?:\S{0,200}/)?"  # bounded: this runs on every command
COMMIT = re.compile(_CMD + r"git\s[^;&|\n]*\bcommit\b")
PUSH = re.compile(_CMD + r"git\s[^;&|\n]*\bpush\b")
GH = re.compile(_CMD + r"gh\s")
FILE_OPTION = re.compile(r"(?:^|\s)(?:-F|--file|--body-file|--notes-file|--input)[ =](\"[^\"]+\"|'[^']+'|\S+)")
FIELD_FILE = re.compile(r"=@(\S+)")  # gh api -F body=@file
CD = re.compile(r"^\s*cd\s+(\"[^\"]+\"|'[^']+'|\S+)")
GIT_C = re.compile(r"\bgit\s[^\n]*?-C\s+(\"[^\"]+\"|'[^']+'|\S+)")


def private(text: str) -> bool:
    return any(not ALLOWED.fullmatch(m.group()) for m in EMAIL.finditer(text.replace("%40", "@")))


def git(directory: str, *args: str) -> str:
    done = subprocess.run(["git", "-C", directory, *args], capture_output=True, text=True, errors="replace", timeout=8)
    return done.stdout if done.returncode == 0 else ""


def actions(command: str, cwd: str) -> list[tuple[str, str]]:
    """Each commit or push part of the command with the directory it runs in; a cd counts for what follows."""
    found, here = [], cwd
    for part in re.split(r"[;&|\n()]+", command):
        if m := CD.search(part):
            path = os.path.join(here, os.path.expanduser(m.group(1).strip("\"'")))
            here = path if os.path.isdir(path) else here
        elif COMMIT.search(part) or PUSH.search(part):
            m = GIT_C.search(part)
            path = os.path.join(here, os.path.expanduser(m.group(1).strip("\"'"))) if m else here
            found.append((part, path if os.path.isdir(path) else here))
    return found


def pushed(part: str, directory: str) -> list[str]:
    """What a push sends: the named refs, everything for --all and the like, else the current branch."""
    try:
        words = shlex.split(part)
    except ValueError:
        words = part.split()
    words = words[words.index("push") + 1 :] if "push" in words else []
    if {"--all", "--branches", "--mirror", "--tags"} & set(words):
        return ["--branches", "--tags", "HEAD"]
    names = [w.lstrip("+").split(":")[0] for w in words if not w.startswith("-")][1:]
    return [n for n in names if n and git(directory, "rev-parse", "--verify", "-q", n + "^{commit}")] or ["HEAD"]


def files(command: str, bases: list[str]) -> list[str]:
    names = [m.group(1).strip("\"'") for m in FILE_OPTION.finditer(command)]
    names += [n.strip("\"'") for n in FIELD_FILE.findall(command)]
    return [os.path.join(b, os.path.expanduser(n)) for n in names for b in bases]


def reason(command: str, cwd: str) -> str:
    command = command.replace("\\\n", " ")
    commit, push, gh = (bool(p.search(command)) for p in (COMMIT, PUSH, GH))
    if not (commit or push or gh):
        return ""
    if private(command):
        return "the command contains a private email address"
    parts = actions(command, cwd)
    for path in files(command, [cwd, *(d for _, d in parts)]):
        if os.path.isfile(path) and os.path.getsize(path) < 5_000_000:
            with open(path, encoding="utf-8", errors="replace") as handle:
                if private(handle.read()):
                    return f"the file {os.path.basename(path)} contains a private email address"
    for part, directory in parts:
        if COMMIT.search(part):
            # Without a configured name git var fails, but the command itself can supply one.
            for who in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"):
                if private(git(directory, "var", who) or git(directory, "-c", "user.name=x", "var", who)):
                    return f"the git identity in {directory} has a private email address; ask the user to change it"
        if PUSH.search(part):
            log = git(directory, "log", "--format=%x1e%h %an %ae %cn %ce %B", *pushed(part, directory), "--not", "--remotes")
            for entry in log.split("\x1e"):
                if private(entry):
                    return f"commit {entry.split()[0]} in {directory}, not pushed yet, contains a private email address"
    return ""


def answer(decision: str, text: str) -> None:
    text = EMAIL.sub("<address>", text)  # a path can hold one
    out = {"hookEventName": "PreToolUse", "permissionDecision": decision, "permissionDecisionReason": text}
    print(json.dumps({"hookSpecificOutput": out}))


def main() -> None:
    if os.environ.get("MAIL_GUARD", "").lower() == "off":
        return
    try:
        data = json.load(sys.stdin)
        found = reason(data.get("tool_input", {}).get("command", ""), data.get("cwd") or os.getcwd())
    except Exception as error:  # a broken guard asks instead of stopping all Bash work
        answer("ask", f"mail-guard failed ({type(error).__name__}); check the command for private email addresses")
        return
    if found:
        answer("deny", f"mail-guard: {found}. GitHub noreply and example.org addresses pass.")


if __name__ == "__main__":
    main()
