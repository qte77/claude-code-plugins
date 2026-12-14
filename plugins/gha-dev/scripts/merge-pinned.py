#!/usr/bin/env python3
"""Serial squash-merge lane, each merge pinned to the head a reviewer approved.

Usage: merge-pinned.py OWNER/REPO NUMBER:REVIEWED_SHA [NUMBER:REVIEWED_SHA ...]
                       [--trust LOGIN ...] [--require-check NAME[/APP_ID] ...] [--timeout MINUTES]
                       [--allow-jobless-failures] [--dry-run]

For each PR, in order, the lane stops at the first refusal and merges nothing after it:

  - Before anything: the PR is open, not a draft, its head equals the reviewed SHA, its author is a trusted bot
    (Dependabot, github-actions) or a login given with --trust, and no closing keyword (close/fix/resolve #N or
    an issue URL, negated or not) is in its title, body or commit messages.
  - Expected checks: every required context of the base branch (rulesets and classic protection, matched by name
    and app id when one is set), every check name seen on the reviewed head, and every --require-check. With
    none at all the lane stops: an empty set would pass by default.
  - Behind the base on a strict branch (or merge state BEHIND): the branch is updated once, pinned to the
    reviewed head, and the next head is accepted if the reviewed head is one of its parents. Any other head
    move stops the lane.
  - The script decides, not the merge state: it waits until every expected check is complete, then requires
    every check-run and commit status to be success, skipped or neutral, each required context to be success,
    and the PR's changed lines to equal the reviewed ones. Only then does a CLEAN or UNSTABLE merge state allow
    the merge, pinned to the current head.
  - Check suites that completed without any check-run and are not green (a workflow run that failed before any
    job started) stop the lane: they leave no check-run, so the checks above cannot see them. On bot-opened PRs
    every pull_request workflow can end this way while only an outside-app check (CodeFactor) reports, which
    shows as UNSTABLE; --allow-jobless-failures prints them as WARN and merges. Queued suites with no
    check-run (an installed app with nothing to run) are printed as WARN.

Residuals by design: after the lane's own update, a workflow on the new head whose name was not on the reviewed
head and has not registered yet is not waited for; the changed-lines check, not a content check, guards the
merge commit that the update adds.

Output: MERGED / STOP lines per PR, then LANE DONE. Exit 0 only when every PR merged (with --dry-run: would
have merged, or stopped at the first branch update; nothing is changed).
Uses the gh CLI and whatever credentials it has; it changes nothing but update-branch and merge calls.
"""

import argparse
import json
import re
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol, TextIO

DEFAULT_TRUSTED = frozenset({"dependabot[bot]", "github-actions[bot]"})
CLOSING = re.compile(
    r"\b(clos(e|es|ed)|fix(es|ed)?|resolv(e|es|ed))\b[\s:]*"
    r"(([\w.-]+/[\w.-]+)?#\d+|https?://github\.com/[\w.-]+/[\w.-]+/issues/\d+)",
    re.I,
)
GREEN = ("success", "skipped", "neutral")
SHA = re.compile(r"^[0-9a-f]{40}$")
STATUS_MAP = {"success": "success", "failure": "failure", "error": "failure"}
POLL_SECONDS = 20
SETTLE_POLLS = 12

Required = set[tuple[str, int | None]]


@dataclass(frozen=True)
class Run:
    name: str
    app_id: int | None
    status: str
    conclusion: str | None


@dataclass(frozen=True)
class Suite:
    app: str
    status: str
    conclusion: str | None
    runs: int


@dataclass
class Options:
    trusted: frozenset[str] = DEFAULT_TRUSTED
    require: Required = field(default_factory=set)
    timeout_s: float = 30 * 60
    dry_run: bool = False
    allow_jobless: bool = False


@dataclass
class State:
    merge_state: str
    strict: bool
    behind_by: int
    updated: bool
    head_moved: bool
    expected: set[str]
    required: Required
    runs: list[Run]
    truncated: bool
    lines_ok: Callable[[], bool]


def changed_lines(diff: str) -> list[str]:
    """Sorted added and removed lines, without file headers, so hunk offsets after an update do not matter."""
    return sorted(line for line in diff.split("\n") if re.match(r"^[+-](?![+-]{2} )", line))


def preflight(pr: dict[str, Any], reviewed: str, trusted: frozenset[str], commit_messages: list[str]) -> list[str]:
    reasons = []
    if pr["state"] != "open":
        reasons.append(f"state {pr['state']}")
    if pr.get("draft"):
        reasons.append("draft")
    if pr["head"]["sha"] != reviewed:
        reasons.append(f"head is {pr['head']['sha']}, reviewed {reviewed}")
    if pr["user"]["login"] not in trusted:
        reasons.append(f"author {pr['user']['login']} is not trusted")
    texts = [pr.get("title") or "", pr.get("body") or "", *commit_messages]
    hits = [m.group(0) for t in texts for m in CLOSING.finditer(t)]
    if hits:
        reasons.append(f"closing keywords {hits}")
    return reasons


def required_contexts(rules: list[dict[str, Any]], branch: dict[str, Any]) -> tuple[Required, bool]:
    """Required (context, app id) pairs and the strict flag, from rules/branches/<base> and branches/<base>."""
    required: Required = set()
    strict = False
    for rule in rules:
        if rule.get("type") != "required_status_checks":
            continue
        params = rule.get("parameters") or {}
        strict = strict or bool(params.get("strict_required_status_checks_policy"))
        for check in params.get("required_status_checks") or []:
            required.add((check["context"], check.get("integration_id")))
    classic = ((branch.get("protection") or {}).get("required_status_checks")) or {}
    for check in classic.get("checks") or []:
        required.add((check["context"], check.get("app_id")))
    return required, strict


def jobless(suites: list[Suite]) -> tuple[list[str], list[str]]:
    """Check suites with no check-run: (completed and not green, still queued or running)."""
    failed, idle = [], []
    for s in suites:
        if s.runs:
            continue
        label = f"{s.app} {s.status}/{s.conclusion} (0 check-runs)"
        if s.status != "completed":
            idle.append(label)
        elif s.conclusion not in GREEN:
            failed.append(label)
    return failed, idle


def satisfies(run: Run, context: str, app_id: int | None) -> bool:
    return run.name == context and (app_id is None or run.app_id == app_id)


def decide(s: State) -> tuple[str, str]:
    """Next step: merge, update, wait, settle (merge state still catching up) or stop, with the reason."""
    if s.merge_state == "dirty":
        return "stop", "conflicts with base"
    if s.merge_state == "draft":
        return "stop", "draft"
    if s.behind_by > 0 and (s.strict or s.merge_state == "behind"):
        if not s.updated:
            return "update", f"{s.behind_by} commit(s) behind on a strict branch"
        if s.head_moved:
            return "stop", "base moved again after the update; review the new state and rerun"
        return "wait", "waiting for the update to land"
    names = s.expected | {ctx for ctx, _ in s.required}
    if not names:
        return "stop", "no checks expected (no required contexts, none on the reviewed head); pass --require-check"
    if s.truncated:
        return "stop", "more than 100 check-runs; refusing to judge a partial list"
    missing = sorted(n for n in s.expected if not any(r.name == n for r in s.runs))
    missing += sorted(ctx for ctx, app in s.required if not any(satisfies(r, ctx, app) for r in s.runs))
    pending = sorted(r.name for r in s.runs if r.status != "completed")
    if missing or pending:
        return "wait", f"missing {sorted(set(missing))}, pending {pending}"
    red = [f"{r.name}={r.conclusion}" for r in s.runs if r.conclusion not in GREEN]
    if red:
        return "stop", f"red checks {red}"
    weak = [
        ctx for ctx, app in s.required if not any(satisfies(r, ctx, app) and r.conclusion == "success" for r in s.runs)
    ]
    if weak:
        return "stop", f"required checks not success {sorted(weak)}"
    if not s.lines_ok():
        return "stop", "changed lines differ from the reviewed diff"
    if s.merge_state in ("clean", "unstable", "has_hooks"):
        return "merge", f"checks green, state {s.merge_state}"
    return "settle", f"checks green, state {s.merge_state}"


class Api(Protocol):
    def pr(self, n: int) -> dict[str, Any]: ...
    def commit_messages(self, n: int) -> list[str]: ...
    def diff(self, n: int) -> str: ...
    def runs(self, sha: str) -> tuple[list[Run], bool]: ...
    def suites(self, sha: str) -> list[Suite]: ...
    def parents(self, sha: str) -> list[str]: ...
    def required(self, base: str) -> tuple[Required, bool]: ...
    def behind_by(self, base: str, sha: str) -> int: ...
    def update_branch(self, n: int, sha: str) -> None: ...
    def merge(self, n: int, sha: str) -> dict[str, Any]: ...


class GhApi:
    def __init__(self, repo: str) -> None:
        self.r = f"repos/{repo}"

    def _raw(self, *args: str) -> str:
        out = subprocess.run(["gh", "api", *args], capture_output=True, text=True, timeout=120)
        if out.returncode != 0:
            raise RuntimeError(f"gh api {args[-1] if args else ''}: {(out.stderr or out.stdout).strip()[:200]}")
        return out.stdout

    def _get(self, path: str) -> Any:
        return json.loads(self._raw(f"{self.r}/{path}"))

    def pr(self, n: int) -> dict[str, Any]:
        return dict(self._get(f"pulls/{n}"))

    def commit_messages(self, n: int) -> list[str]:
        commits = self._get(f"pulls/{n}/commits?per_page=100")
        if len(commits) >= 100:
            raise RuntimeError("100 or more commits; commit messages may be truncated")
        return [c["commit"]["message"] for c in commits]

    def diff(self, n: int) -> str:
        return self._raw(f"{self.r}/pulls/{n}", "-H", "Accept: application/vnd.github.diff")

    def runs(self, sha: str) -> tuple[list[Run], bool]:
        cr = self._get(f"commits/{sha}/check-runs?per_page=100")
        st = self._get(f"commits/{sha}/status?per_page=100")
        runs = [Run(r["name"], (r.get("app") or {}).get("id"), r["status"], r["conclusion"]) for r in cr["check_runs"]]
        for s in st["statuses"]:
            done = s["state"] != "pending"
            runs.append(Run(s["context"], None, "completed" if done else "in_progress", STATUS_MAP.get(s["state"])))
        truncated = cr["total_count"] > len(cr["check_runs"]) or st["total_count"] > len(st["statuses"])
        return runs, truncated

    def suites(self, sha: str) -> list[Suite]:
        page = self._get(f"commits/{sha}/check-suites?per_page=100")
        if page["total_count"] > len(page["check_suites"]):
            raise RuntimeError("more than 100 check suites; refusing to judge a partial list")
        return [
            Suite((s.get("app") or {}).get("slug") or "?", s["status"], s["conclusion"], s["latest_check_runs_count"])
            for s in page["check_suites"]
        ]

    def parents(self, sha: str) -> list[str]:
        return [p["sha"] for p in self._get(f"commits/{sha}")["parents"]]

    def required(self, base: str) -> tuple[Required, bool]:
        return required_contexts(self._get(f"rules/branches/{base}"), self._get(f"branches/{base}"))

    def behind_by(self, base: str, sha: str) -> int:
        return int(self._get(f"compare/{base}...{sha}")["behind_by"])

    def update_branch(self, n: int, sha: str) -> None:
        self._raw("-X", "PUT", f"{self.r}/pulls/{n}/update-branch", "-f", f"expected_head_sha={sha}")

    def merge(self, n: int, sha: str) -> dict[str, Any]:
        return dict(
            json.loads(
                self._raw("-X", "PUT", f"{self.r}/pulls/{n}/merge", "-f", "merge_method=squash", "-f", f"sha={sha}")
            )
        )


def run_pr(
    api: Api,
    repo: str,
    n: int,
    reviewed: str,
    opts: Options,
    sleep: Callable[[float], None],
    clock: Callable[[], float],
    out: TextIO,
) -> bool:
    def stop(why: str) -> bool:
        print(f"STOP {repo}#{n}: {why}", file=out, flush=True)
        return False

    pr = api.pr(n)
    reasons = preflight(pr, reviewed, opts.trusted, api.commit_messages(n))
    if reasons:
        return stop("; ".join(reasons))
    want = changed_lines(api.diff(n))
    reviewed_runs, reviewed_truncated = api.runs(reviewed)
    if reviewed_truncated:
        return stop("more than 100 checks on the reviewed head; refusing to judge a partial list")
    if api.pr(n)["head"]["sha"] != reviewed:
        return stop("head moved while reading the reviewed diff")
    base = pr["base"]["ref"]
    required, strict = api.required(base)
    required |= opts.require
    expected = {r.name for r in reviewed_runs} | {ctx for ctx, _ in opts.require}
    head, updated, settles = reviewed, False, 0
    deadline = clock() + opts.timeout_s
    while True:
        pr = api.pr(n)
        if pr["state"] != "open":
            return stop(f"state {pr['state']}")
        if pr["head"]["sha"] != head:
            if not (updated and head == reviewed):
                return stop(f"head moved to {pr['head']['sha']} without an update by this lane")
            if reviewed not in api.parents(pr["head"]["sha"]):
                return stop(f"new head {pr['head']['sha']} is not an update of the reviewed head")
            head = pr["head"]["sha"]
        runs, truncated = api.runs(head)
        state = State(
            merge_state=pr["mergeable_state"],
            strict=strict,
            behind_by=api.behind_by(base, head),
            updated=updated,
            head_moved=head != reviewed,  # the update landed; still behind means the base moved again
            expected=expected,
            required=required,
            runs=runs,
            truncated=truncated,
            lines_ok=lambda: changed_lines(api.diff(n)) == want,
        )
        action, why = decide(state)
        if action == "stop":
            return stop(f"{why} (head {head})")
        if action == "update":
            if opts.dry_run:
                print(f"DRY {repo}#{n}: would update the branch ({why})", file=out, flush=True)
                return True
            api.update_branch(n, head)
            updated = True
        elif action == "merge":
            if api.pr(n)["head"]["sha"] != head:
                return stop("head moved just before the merge")
            failed, idle = jobless(api.suites(head))
            if failed and not opts.allow_jobless:
                return stop(f"workflow runs failed before any job: {failed}; see --allow-jobless-failures")
            for warning in failed + idle:
                print(f"WARN {repo}#{n}: check suite {warning}", file=out, flush=True)
            if opts.dry_run:
                print(f"DRY {repo}#{n}: would merge at {head[:8]} ({why})", file=out, flush=True)
                return True
            res = api.merge(n, head)
            if not res.get("merged"):
                return stop(f"merge refused: {str(res)[:200]}")
            print(
                f"MERGED {repo}#{n} reviewed {reviewed[:8]} head {head[:8]} squash {res['sha']} checks={len(runs)}",
                file=out,
                flush=True,
            )
            return True
        elif action == "settle":
            settles += 1
            if settles > SETTLE_POLLS:
                return stop(f"{why} (head {head})")
        if clock() > deadline:
            return stop(f"timed out: {why} (head {head})")
        sleep(POLL_SECONDS)


def parse_args(argv: list[str]) -> tuple[str, list[tuple[int, str]], Options]:
    p = argparse.ArgumentParser(description="Serial squash-merge lane pinned to reviewed heads.")
    p.add_argument("repo", help="OWNER/REPO")
    p.add_argument("pairs", nargs="+", help="NUMBER:REVIEWED_SHA (full 40-character SHA)")
    p.add_argument("--trust", action="append", default=[], help="extra trusted PR author login")
    p.add_argument("--require-check", action="append", default=[], help="NAME or NAME/APP_ID that must be success")
    p.add_argument("--timeout", type=float, default=30, help="minutes to wait for checks per PR")
    p.add_argument(
        "--allow-jobless-failures",
        action="store_true",
        help="merge even when check suites failed without any check-run (printed as WARN)",
    )
    p.add_argument("--dry-run", action="store_true", help="read and decide only; never update or merge")
    a = p.parse_args(argv)
    pairs = []
    for item in a.pairs:
        num, _, sha = item.partition(":")
        if not num.isdigit() or not SHA.match(sha):
            p.error(f"{item}: want NUMBER:FULL_40_CHAR_SHA")
        pairs.append((int(num), sha))
    require: Required = set()
    for spec in a.require_check:
        name, _, app = spec.rpartition("/") if spec.rsplit("/", 1)[-1].isdigit() else (spec, "", "")
        require.add((name, int(app) if app else None))
    trusted = frozenset(DEFAULT_TRUSTED | set(a.trust))
    return a.repo, pairs, Options(trusted, require, a.timeout * 60, a.dry_run, a.allow_jobless_failures)


def main() -> int:
    repo, pairs, opts = parse_args(sys.argv[1:])
    api = GhApi(repo)
    for n, sha in pairs:
        try:
            ok = run_pr(api, repo, n, sha, opts, time.sleep, time.monotonic, sys.stdout)
        except (RuntimeError, KeyError, ValueError, subprocess.TimeoutExpired) as exc:
            print(f"STOP {repo}#{n}: {exc}", flush=True)
            ok = False
        if not ok:
            return 1
    print(f"LANE DONE {repo}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
