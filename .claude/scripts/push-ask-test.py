"""Matcher check for the `git push` ask rules in the workspace-setup and workspace-sandbox settings templates.

Risky pushes must match an ask rule. Pushes that name a feature branch must not, so the permission mode decides.
Usage: python3 .claude/scripts/push-ask-test.py [template.json ...] (default: both templates)

This models Claude Code's Bash rule matching; it is not the real matcher. Each rule is matched under two readings of
a `*`, and every row must give the same verdict under both. Sources (code.claude.com/docs/en/permissions, Wildcard
patterns, read 2026-12-08):
- "A `*` can go anywhere in the rule" and "matches any text, including spaces". Whether a `*` in the middle of a
  rule matches empty text is not stated. Reading "loose" lets it; reading "strict" does not.
- A `*` at the very end "stands in for whatever text is in its place"; both readings let it match empty text
  (assumed, as in shell globs; not stated for a `*` with no space before it).
- "A `*` at the end, with a space before it, also matches the bare command", but only "when the trailing `*` is the
  rule's only wildcard". Both readings follow this.
- "The `:*` suffix is an equivalent way to write a trailing wildcard". It is only recognised at the end, so a rule
  ending in `:*` (such as one meant for `git push origin :branch`) matches every longer command instead.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = [
    ROOT / "plugins/workspace-setup/settings/settings-base.json",
    ROOT / "plugins/workspace-sandbox/settings/settings-sandbox.json",
]

ASK = [
    # The current branch, with no refspec or with HEAD: in a fork or a repo of another owner no ruleset guards the
    # default branch, so these ask.
    "git push",
    "git push origin",
    "git push -u origin",
    "git push --set-upstream origin",
    "git push origin HEAD",
    "git push -u origin HEAD",
    "git push HEAD",
    # The default branch by name
    "git push origin main",
    "git push origin master",
    "git push -u origin main",
    "git push origin HEAD:main",
    "git push origin HEAD:refs/heads/main",
    "git push origin refs/heads/master",
    "git push origin feat/x:master",
    "git push origin main --tags",
    # Force, forced refspec, delete, prune, mirror, all
    "git push --force",
    "git push --force origin feat/x",
    "git push origin feat/x --force",
    "git push --force-with-lease origin feat/x",
    "git push origin feat/x --force-with-lease=feat/x",
    "git push -f origin feat/x",
    "git push origin feat/x -f",
    "git push -uf origin feat/x",
    "git push -fu origin feat/x",
    "git push origin +feat/x",
    "git push +feat/x",
    "git push origin --delete feat/x",
    "git push --delete origin feat/x",
    "git push -d origin feat/x",
    "git push origin :main",
    "git push --prune origin",
    "git push --mirror",
    "git push --mirror origin",
    "git push --all",
    "git push --all origin",
    # Global options before the subcommand, which `Bash(git push *)` does not match
    "git -C /tmp/r push origin feat/x",
    "git -c push.default=current push origin feat/x",
    "git --git-dir=/tmp/r/.git push origin feat/x",
    "git --work-tree=/tmp/r push origin feat/x",
]
PASS = [
    "git push origin feat/x",
    "git push -u origin feat/x",
    "git push --set-upstream origin feat/x",
    "git push origin my-feature",
    "git push origin feat/main-menu",
    "git push origin fix/master-plan",
    "git push origin HEAD:feat/x",
    "git push -u origin HEAD:feat/x",
    "git push origin feat/x --follow-tags",
    "git push --dry-run origin feat/x",
    "git push origin v1.2.3",
    # Not a push
    "git status",
    "git -C /tmp/r log --oneline",
    "git -C /tmp/r log --grep=push",
    "git commit -m 'push fix'",
]


def matcher(rule: str, strict: bool):
    """Compile the text inside Bash(...) to a full-match predicate."""
    if rule.endswith(":*"):
        rule = rule[:-2] + " *"
    if rule.count("*") == 1 and rule.endswith(" *"):
        rx = re.escape(rule[:-2]) + "( .*)?"
    else:
        rx = (".+" if strict else ".*").join(re.escape(part) for part in rule.split("*"))
        if rule.endswith("*"):
            rx = rx[:-2] + ".*"
    return re.compile(rx, re.DOTALL).fullmatch


def push_asks(path: Path) -> list[str]:
    asks = json.loads(path.read_text(encoding="utf-8"))["permissions"]["ask"]
    return sorted(a[5:-1] for a in asks if a.startswith("Bash(git ") and "push" in a)


def main() -> int:
    paths = [Path(p) for p in sys.argv[1:]] or TEMPLATES
    sets = {p: push_asks(p) for p in paths}
    fail = 0
    for path, rules in sets.items():
        for strict in (False, True):
            fns = [matcher(r, strict) for r in rules]
            for cmd, want in [(c, True) for c in ASK] + [(c, False) for c in PASS]:
                got = any(f(cmd) for f in fns)
                if got != want:
                    fail += 1
                    print(
                        f"FAIL {path.name} {'strict' if strict else 'loose'}: want {'ask' if want else 'pass'},"
                        f" got {'ask' if got else 'pass'}: {cmd}"
                    )
        if {"git push:*", "git push *"} & set(rules):
            fail += 1
            print(f"FAIL {path.name}: a blanket git push ask is still present")
    if len({tuple(r) for r in sets.values()}) > 1:
        fail += 1
        print("FAIL the templates' git push ask rules differ")
    print(f"push-ask: {len(ASK) + len(PASS)} rows x 2 readings x {len(paths)} templates, {fail} failures")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
