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
    reviewed head. The next head is accepted only if it has exactly two parents, the reviewed head and a commit
    already in the base. Any other head move stops the lane. A PR that could never merge (no checks expected,
    a truncated check list) stops before any update.
  - The script decides, not the merge state: it waits until every expected check is complete and no GitHub
    Actions check suite is still queued or running without a check-run, then requires every check-run and
    commit status to be success, skipped or neutral, each required context to be success, and the PR diff to
    match the reviewed one. Only then does a CLEAN or UNSTABLE merge state allow the merge, pinned to the
    current head.
  - The diff match is per file and in order: file headers, mode, rename and binary lines and every added or
    removed line must be the same. Hunk positions, context lines and index lines are ignored, since a branch
    update shifts them (a binary file keeps its new blob id).
  - Check suites that completed without any check-run and are not green (a workflow run that failed before any
    job started) stop the lane: they leave no check-run, so the checks above cannot see them. On bot-opened PRs
    every pull_request workflow can end this way while only an outside-app check (CodeFactor) reports, which
    shows as UNSTABLE; --allow-jobless-failures prints them as WARN and merges. Queued suites with no
    check-run from other apps (an installed app with nothing to run) are printed as WARN.

Residuals by design: after the lane's own update, a workflow on the new head whose name was not on the reviewed
head and has not created its check suite yet is not waited for; an added line moved to another place in the same
file, with the same order of changed lines and hunks, matches the reviewed diff, because context is ignored.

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
    suites: list[Suite] = field(default_factory=list)
    allow_jobless: bool = False


def _header_line(line: str, new_blob: str) -> list[str]:
    """Signature entries for one line of a file header (before its first hunk)."""
    if line.startswith("index "):
        return []
    if line.startswith("Binary files ") or line == "GIT binary patch":
        return [f"binary {new_blob}", line]
    return [line] if line else []


def _index_blob(line: str) -> str:
    """The new blob id of an "index OLD..NEW [MODE]" line; ValueError when it has another shape."""
    parts = line.split()
    old, sep, new = parts[1].partition("..") if len(parts) > 1 else ("", "", "")
    if not (old and sep and new):
        raise ValueError(f"malformed index line in the diff: {line[:80]!r}")
    return new


def _hunk_line(line: str) -> list[str]:
    """Signature entries for one line inside a hunk; ValueError for a line without a hunk prefix."""
    if not line or line[0] not in " +-\\":
        raise ValueError(f"line without a hunk prefix in the diff: {line[:80]!r}")
    return [] if line[0] == " " else [line]


def diff_signature(diff: str) -> list[str]:
    """Per file and in order: headers, mode/rename/binary lines and changed lines; no positions or context.

    Lines split on LF only, so a CR stays part of its line. Inside a hunk every line must start with a
    space, +, - or a backslash (anything else is refused), so only "diff --git" starts a new file.
    """
    sig: list[str] = []
    in_hunk, new_blob = False, ""
    lines = diff.split("\n")
    if lines[-1] == "":
        lines.pop()
    for line in lines:
        if line.startswith("diff --git "):
            in_hunk, new_blob = False, ""
            sig.append(line)
        elif line.startswith("@@"):
            in_hunk = True
            sig.append("@@")
        elif in_hunk:
            sig.extend(_hunk_line(line))
        else:
            if line.startswith("index "):
                new_blob = _index_blob(line)
            sig.extend(_header_line(line, new_blob))
    return sig


def update_ok(parents: list[str], reviewed: str, in_base: Callable[[str], bool]) -> bool:
    """A branch update is a merge commit of exactly the reviewed head and a commit already in the base."""
    if len(parents) != 2 or reviewed not in parents:
        return False
    other = parents[1] if parents[0] == reviewed else parents[0]
    return in_base(other)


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


Verdict = tuple[str, str] | None


def _gate_shape(s: State) -> Verdict:
    """Stops that no update or wait can fix, checked before any write."""
    if s.merge_state in ("dirty", "draft"):
        return "stop", "conflicts with base" if s.merge_state == "dirty" else "draft"
    if not (s.expected | {ctx for ctx, _ in s.required}):
        return "stop", "no checks expected (no required contexts, none on the reviewed head); pass --require-check"
    if s.truncated:
        return "stop", "more than 100 check-runs; refusing to judge a partial list"
    return None


def _gate_update(s: State) -> Verdict:
    if not (s.behind_by > 0 and (s.strict or s.merge_state == "behind")):
        return None
    if not s.updated:
        return "update", f"{s.behind_by} commit(s) behind on a strict branch"
    if s.head_moved:
        return "stop", "base moved again after the update; review the new state and rerun"
    return "wait", "waiting for the update to land"


def _gate_checks(s: State) -> Verdict:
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
    return None


def _gate_suites(s: State) -> Verdict:
    queued = [x.app for x in s.suites if x.app == "github-actions" and not x.runs and x.status != "completed"]
    if queued:
        return "wait", f"{len(queued)} GitHub Actions check suite(s) queued without a check-run"
    failed, _ = jobless(s.suites)
    if failed and not s.allow_jobless:
        return "stop", f"workflow runs failed before any job: {failed}; see --allow-jobless-failures"
    return None


def decide(s: State) -> tuple[str, str]:
    """Next step: merge, update, wait, settle (merge state still catching up) or stop, with the reason."""
    for gate in (_gate_shape, _gate_update, _gate_checks, _gate_suites):
        verdict = gate(s)
        if verdict:
            return verdict
    if not s.lines_ok():
        return "stop", "changed lines differ from the reviewed diff"
    if s.merge_state in ("clean", "unstable", "has_hooks"):
        return "merge", f"checks green, state {s.merge_state}"
    return "settle", f"checks green, state {s.merge_state}"


class Api(Protocol):
    def pr(self, n: int) -> dict[str, Any]: ...
    def commit_messages(self, n: int) -> list[str]: ...
    def diff(self, base: str, sha: str) -> str: ...
    def runs(self, sha: str) -> tuple[list[Run], bool]: ...
    def suites(self, sha: str) -> list[Suite]: ...
    def parents(self, sha: str) -> list[str]: ...
    def in_base(self, base: str, sha: str) -> bool: ...
    def required(self, base: str) -> tuple[Required, bool]: ...
    def behind_by(self, base: str, sha: str) -> int: ...
    def update_branch(self, n: int, sha: str) -> None: ...
    def merge(self, n: int, sha: str) -> dict[str, Any]: ...


Runner = Callable[..., subprocess.CompletedProcess[bytes]]


class GhApi:
    def __init__(self, repo: str, runner: Runner = subprocess.run) -> None:
        self.r = f"repos/{repo}"
        self.runner = runner

    def _raw(self, *args: str) -> str:
        # Bytes, decoded without newline translation: text mode would turn a bare CR into a line break.
        out = self.runner(["gh", "api", *args], capture_output=True, timeout=120)
        if out.returncode != 0:
            err = (out.stderr or out.stdout).decode("utf-8", "replace").strip()[:200]
            raise RuntimeError(f"gh api {args[-1] if args else ''}: {err}")
        return out.stdout.decode("utf-8")

    def _get(self, path: str) -> Any:
        return json.loads(self._raw(f"{self.r}/{path}"))

    def pr(self, n: int) -> dict[str, Any]:
        return dict(self._get(f"pulls/{n}"))

    def commit_messages(self, n: int) -> list[str]:
        commits = self._get(f"pulls/{n}/commits?per_page=100")
        if len(commits) >= 100:
            raise RuntimeError("100 or more commits; commit messages may be truncated")
        return [c["commit"]["message"] for c in commits]

    def diff(self, base: str, sha: str) -> str:
        """The diff of sha against its merge base with base, as the PR shows it, but pinned to sha."""
        return self._raw(f"{self.r}/compare/{base}...{sha}", "-H", "Accept: application/vnd.github.diff")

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

    def in_base(self, base: str, sha: str) -> bool:
        return int(self._get(f"compare/{base}...{sha}")["ahead_by"]) == 0

    def required(self, base: str) -> tuple[Required, bool]:
        rules = self._get(f"rules/branches/{base}?per_page=100")
        if len(rules) >= 100:
            raise RuntimeError("100 or more branch rules; refusing to judge a partial list")
        return required_contexts(rules, self._get(f"branches/{base}"))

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


@dataclass
class Lane:
    """One PR through the lane: read the reviewed state, then poll until merge or stop."""

    api: Api
    repo: str
    n: int
    reviewed: str
    opts: Options
    clock: Callable[[], float]
    out: TextIO
    base: str = ""
    want: list[str] = field(default_factory=list)
    expected: set[str] = field(default_factory=set)
    required: Required = field(default_factory=set)
    strict: bool = False
    head: str = ""
    updated: bool = False
    settles: int = 0
    deadline: float = 0.0

    def say(self, word: str, text: str) -> None:
        print(f"{word} {self.repo}#{self.n}: {text}", file=self.out, flush=True)

    def stop(self, why: str) -> bool:
        self.say("STOP", why)
        return False

    def prepare(self) -> str | None:
        """Read what the reviewer approved; a reason to stop, or None."""
        pr = self.api.pr(self.n)
        reasons = preflight(pr, self.reviewed, self.opts.trusted, self.api.commit_messages(self.n))
        if reasons:
            return "; ".join(reasons)
        self.base = pr["base"]["ref"]
        self.want = diff_signature(self.api.diff(self.base, self.reviewed))
        runs, truncated = self.api.runs(self.reviewed)
        if truncated:
            return "more than 100 checks on the reviewed head; refusing to judge a partial list"
        if self.api.pr(self.n)["head"]["sha"] != self.reviewed:
            return "head moved while reading the reviewed diff"
        required, self.strict = self.api.required(self.base)
        self.required = required | self.opts.require
        self.expected = {r.name for r in runs} | {ctx for ctx, _ in self.opts.require}
        self.head, self.deadline = self.reviewed, self.clock() + self.opts.timeout_s
        return None

    def follow(self, new: str) -> str | None:
        """Accept a head move only as this lane's own update of the reviewed head; else a reason to stop."""
        if not (self.updated and self.head == self.reviewed):
            return f"head moved to {new} without an update by this lane"
        if not update_ok(self.api.parents(new), self.reviewed, lambda sha: self.api.in_base(self.base, sha)):
            return f"new head {new} is not a merge of the reviewed head with the base"
        self.head = new
        return None

    def state(self, pr: dict[str, Any]) -> State:
        runs, truncated = self.api.runs(self.head)
        return State(
            merge_state=pr["mergeable_state"],
            strict=self.strict,
            behind_by=self.api.behind_by(self.base, self.head),
            updated=self.updated,
            head_moved=self.head != self.reviewed,  # the update landed; still behind means the base moved again
            expected=self.expected,
            required=self.required,
            runs=runs,
            truncated=truncated,
            lines_ok=lambda: diff_signature(self.api.diff(self.base, self.head)) == self.want,
            suites=self.api.suites(self.head),
            allow_jobless=self.opts.allow_jobless,
        )

    def update(self, why: str) -> bool | None:
        if self.opts.dry_run:
            self.say("DRY", f"would update the branch ({why})")
            return True
        self.api.update_branch(self.n, self.head)
        self.updated = True
        return None

    def merge(self, state: State, why: str) -> bool:
        pr = self.api.pr(self.n)
        if pr["head"]["sha"] != self.head:
            return self.stop("head moved just before the merge")
        if pr["base"]["ref"] != self.base:
            return self.stop(f"base branch changed from {self.base} to {pr['base']['ref']}; review again")
        failed, idle = jobless(state.suites)
        for warning in failed + idle:
            self.say("WARN", f"check suite {warning}")
        if self.opts.dry_run:
            self.say("DRY", f"would merge at {self.head[:8]} ({why})")
            return True
        res = self.api.merge(self.n, self.head)
        if not res.get("merged"):
            return self.stop(f"merge refused: {str(res)[:200]}")
        print(
            f"MERGED {self.repo}#{self.n} reviewed {self.reviewed[:8]} head {self.head[:8]} squash {res['sha']}"
            f" checks={len(state.runs)}",
            file=self.out,
            flush=True,
        )
        return True

    def step(self) -> bool | None:
        """One poll: True or False when the PR is done, None to poll again."""
        pr = self.api.pr(self.n)
        if pr["state"] != "open":
            return self.stop(f"state {pr['state']}")
        if pr["head"]["sha"] != self.head:
            refusal = self.follow(pr["head"]["sha"])
            if refusal:
                return self.stop(refusal)
        state = self.state(pr)
        action, why = decide(state)
        if action == "stop":
            return self.stop(f"{why} (head {self.head})")
        if action == "merge":
            return self.merge(state, why)
        if action == "update":
            return self.update(why)
        self.settles += action == "settle"
        if self.settles > SETTLE_POLLS:
            return self.stop(f"{why} (head {self.head})")
        if self.clock() > self.deadline:
            return self.stop(f"timed out: {why} (head {self.head})")
        return None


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
    lane = Lane(api, repo, n, reviewed, opts, clock, out)
    refusal = lane.prepare()
    if refusal:
        return lane.stop(refusal)
    while (done := lane.step()) is None:
        sleep(POLL_SECONDS)
    return done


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
