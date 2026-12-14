"""Tests for merge-pinned.py (stdlib unittest; run: python3 -m unittest discover -s plugins/gha-dev/scripts)."""

import importlib.util
import io
import pathlib
import unittest
from typing import Any

_SPEC = importlib.util.spec_from_file_location("merge_pinned", pathlib.Path(__file__).with_name("merge-pinned.py"))
assert _SPEC is not None and _SPEC.loader is not None
mp = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(mp)

REVIEWED = "a" * 40
UPDATED = "b" * 40
CODEFACTOR = 25603
ACTIONS = 15368
DIFF = "diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -1 +1 @@\n-old\n+new\n"


def run(name: str, app: int | None = ACTIONS, status: str = "completed", conclusion: str | None = "success") -> Any:
    return mp.Run(name=name, app_id=app, status=status, conclusion=conclusion)


class ChangedLines(unittest.TestCase):
    def test_keeps_changed_lines_and_drops_headers_and_context(self) -> None:
        diff = "diff --git a/x b/x\nindex 1..2 100644\n--- a/x\n+++ b/x\n@@ -1,2 +1,2 @@\n ctx\n-old\n+new\n"
        self.assertEqual(mp.changed_lines(diff), ["+new", "-old"])

    def test_hunk_offsets_do_not_matter(self) -> None:
        moved = DIFF.replace("@@ -1 +1 @@", "@@ -9 +9 @@")
        self.assertEqual(mp.changed_lines(DIFF), mp.changed_lines(moved))


class Preflight(unittest.TestCase):
    def pr(self, **kw: Any) -> dict[str, Any]:
        base = {
            "state": "open",
            "draft": False,
            "head": {"sha": REVIEWED},
            "user": {"login": "dependabot[bot]"},
            "title": "chore: bump x",
            "body": "Refs #12",
        }
        base.update(kw)
        return base

    def test_clean_bot_pr_passes(self) -> None:
        self.assertEqual(mp.preflight(self.pr(), REVIEWED, mp.DEFAULT_TRUSTED, []), [])

    def test_moved_head_fails(self) -> None:
        reasons = mp.preflight(self.pr(head={"sha": UPDATED}), REVIEWED, mp.DEFAULT_TRUSTED, [])
        self.assertTrue(any("reviewed" in r for r in reasons))

    def test_untrusted_author_fails_unless_trusted_by_flag(self) -> None:
        pr = self.pr(user={"login": "someone"})
        self.assertTrue(mp.preflight(pr, REVIEWED, mp.DEFAULT_TRUSTED, []))
        self.assertEqual(mp.preflight(pr, REVIEWED, mp.DEFAULT_TRUSTED | {"someone"}, []), [])

    def test_closed_or_draft_fails(self) -> None:
        self.assertTrue(mp.preflight(self.pr(state="closed"), REVIEWED, mp.DEFAULT_TRUSTED, []))
        self.assertTrue(mp.preflight(self.pr(draft=True), REVIEWED, mp.DEFAULT_TRUSTED, []))

    def test_closing_keyword_in_title_body_or_commit_fails(self) -> None:
        self.assertTrue(mp.preflight(self.pr(body="fixes #3"), REVIEWED, mp.DEFAULT_TRUSTED, []))
        self.assertTrue(mp.preflight(self.pr(title="Closes org/repo#3"), REVIEWED, mp.DEFAULT_TRUSTED, []))
        self.assertTrue(mp.preflight(self.pr(), REVIEWED, mp.DEFAULT_TRUSTED, ["resolved #9 in passing"]))

    def test_closing_keyword_with_issue_url_fails(self) -> None:
        body = "Closes https://github.com/o/r/issues/3"
        self.assertTrue(mp.preflight(self.pr(body=body), REVIEWED, mp.DEFAULT_TRUSTED, []))

    def test_negated_closing_keyword_still_fails(self) -> None:
        self.assertTrue(mp.preflight(self.pr(body="does not close #4"), REVIEWED, mp.DEFAULT_TRUSTED, []))


class RequiredContexts(unittest.TestCase):
    def test_reads_rulesets_and_branch_protection(self) -> None:
        rules = [
            {
                "type": "required_status_checks",
                "parameters": {
                    "strict_required_status_checks_policy": True,
                    "required_status_checks": [{"context": "CodeFactor", "integration_id": CODEFACTOR}],
                },
            },
            {"type": "pull_request", "parameters": {}},
        ]
        branch = {"protection": {"required_status_checks": {"checks": [{"context": "lint", "app_id": None}]}}}
        required, strict = mp.required_contexts(rules, branch)
        self.assertEqual(required, {("CodeFactor", CODEFACTOR), ("lint", None)})
        self.assertTrue(strict)

    def test_no_rules_is_empty_and_not_strict(self) -> None:
        self.assertEqual(mp.required_contexts([], {}), (set(), False))


class Jobless(unittest.TestCase):
    def test_splits_failed_from_idle_and_ignores_suites_with_runs(self) -> None:
        suites = [
            JOBLESS_FAIL,
            mp.Suite("github-actions", "completed", "startup_failure", 0),
            mp.Suite("github-actions", "completed", "success", 0),
            mp.Suite("cirrus-ci", "queued", None, 0),
            mp.Suite("github-actions", "completed", "failure", 2),
        ]
        failed, idle = mp.jobless(suites)
        self.assertEqual(len(failed), 2)
        self.assertEqual(idle, ["cirrus-ci queued/None (0 check-runs)"])


def state(**kw: Any) -> Any:
    base: dict[str, Any] = {
        "merge_state": "clean",
        "strict": True,
        "behind_by": 0,
        "updated": False,
        "head_moved": False,
        "expected": {"CodeFactor"},
        "required": {("CodeFactor", CODEFACTOR)},
        "runs": [run("CodeFactor", CODEFACTOR)],
        "truncated": False,
        "lines_ok": lambda: True,
    }
    base.update(kw)
    return mp.State(**base)


class Decide(unittest.TestCase):
    def test_clean_and_green_merges(self) -> None:
        self.assertEqual(mp.decide(state())[0], "merge")

    def test_unstable_bot_pr_with_only_required_check_green_and_nothing_to_update_merges(self) -> None:
        # cc-senses-plugin#176: only CodeFactor reported; an Actions suite had no check-runs.
        self.assertEqual(mp.decide(state(merge_state="unstable"))[0], "merge")

    def test_conflict_and_draft_stop(self) -> None:
        self.assertEqual(mp.decide(state(merge_state="dirty"))[0], "stop")
        self.assertEqual(mp.decide(state(merge_state="draft"))[0], "stop")

    def test_behind_on_strict_branch_updates_once(self) -> None:
        self.assertEqual(mp.decide(state(behind_by=2))[0], "update")
        self.assertEqual(mp.decide(state(behind_by=2, updated=True))[0], "wait")
        self.assertEqual(mp.decide(state(behind_by=1, updated=True, head_moved=True))[0], "stop")

    def test_behind_state_without_strict_rule_still_updates(self) -> None:
        self.assertEqual(mp.decide(state(strict=False, behind_by=1, merge_state="behind"))[0], "update")

    def test_behind_on_non_strict_branch_merges_without_update(self) -> None:
        self.assertEqual(mp.decide(state(strict=False, behind_by=3))[0], "merge")

    def test_nothing_to_check_fails_closed(self) -> None:
        action, why = mp.decide(state(expected=set(), required=set(), runs=[]))
        self.assertEqual(action, "stop")
        self.assertIn("no checks", why)

    def test_missing_or_pending_check_waits(self) -> None:
        self.assertEqual(mp.decide(state(runs=[]))[0], "wait")
        pending = [run("CodeFactor", CODEFACTOR, status="in_progress", conclusion=None)]
        self.assertEqual(mp.decide(state(runs=pending))[0], "wait")

    def test_any_red_check_stops_even_when_not_required(self) -> None:
        runs = [run("CodeFactor", CODEFACTOR), run("lint", conclusion="failure")]
        action, why = mp.decide(state(runs=runs, merge_state="unstable"))
        self.assertEqual(action, "stop")
        self.assertIn("lint=failure", why)

    def test_required_check_from_another_app_does_not_count(self) -> None:
        runs = [run("CodeFactor", ACTIONS)]
        self.assertEqual(mp.decide(state(runs=runs))[0], "wait")

    def test_required_check_must_be_success(self) -> None:
        runs = [run("CodeFactor", CODEFACTOR, conclusion="skipped")]
        self.assertEqual(mp.decide(state(runs=runs))[0], "stop")

    def test_truncated_check_list_stops(self) -> None:
        self.assertEqual(mp.decide(state(truncated=True))[0], "stop")

    def test_changed_lines_differ_stops(self) -> None:
        self.assertEqual(mp.decide(state(lines_ok=lambda: False))[0], "stop")

    def test_blocked_or_unknown_after_green_settles(self) -> None:
        self.assertEqual(mp.decide(state(merge_state="blocked"))[0], "settle")
        self.assertEqual(mp.decide(state(merge_state="unknown"))[0], "settle")


JOBLESS_FAIL = mp.Suite("github-actions", "completed", "failure", 0)


class FakeApi:
    """Scripted GitHub: PR reads return successive entries; the last one repeats."""

    def __init__(self, prs: list[dict[str, Any]], runs: dict[str, list[Any]], behind: list[int]) -> None:
        self.prs, self.runs_by_sha, self.behind_seq = prs, runs, behind
        self.calls: list[tuple[Any, ...]] = []

    def pr(self, n: int) -> dict[str, Any]:
        return self.prs.pop(0) if len(self.prs) > 1 else self.prs[0]

    def commit_messages(self, n: int) -> list[str]:
        return ["chore: bump"]

    def diff(self, n: int) -> str:
        return DIFF

    def runs(self, sha: str) -> tuple[list[Any], bool]:
        return self.runs_by_sha.get(sha, []), False

    suite_list: list[Any] = []
    parent_map: dict[str, list[str]] = {UPDATED: [REVIEWED, "d" * 40]}

    def suites(self, sha: str) -> list[Any]:
        return self.suite_list

    def parents(self, sha: str) -> list[str]:
        return self.parent_map.get(sha, [])

    def required(self, base: str) -> tuple[set[tuple[str, int | None]], bool]:
        return {("CodeFactor", CODEFACTOR)}, True

    def behind_by(self, base: str, sha: str) -> int:
        return self.behind_seq.pop(0) if len(self.behind_seq) > 1 else self.behind_seq[0]

    def update_branch(self, n: int, sha: str) -> None:
        self.calls.append(("update", n, sha))

    def merge(self, n: int, sha: str) -> dict[str, Any]:
        self.calls.append(("merge", n, sha))
        return {"merged": True, "sha": "c" * 40}


def pr(head: str, merge_state: str = "clean") -> dict[str, Any]:
    return {
        "state": "open",
        "draft": False,
        "head": {"sha": head},
        "base": {"ref": "main"},
        "user": {"login": "github-actions[bot]"},
        "title": "chore(release): bump",
        "body": "",
        "mergeable_state": merge_state,
    }


class RunPr(unittest.TestCase):
    def go(self, api: FakeApi) -> tuple[bool, str]:
        out = io.StringIO()
        ok = mp.run_pr(api, "o/r", 7, REVIEWED, mp.Options(), sleep=lambda s: None, clock=lambda: 0.0, out=out)
        return ok, out.getvalue()

    def unstable_bot_pr(self) -> FakeApi:
        # cc-senses-plugin#176: only CodeFactor reported; the lint workflow run failed with 0 jobs.
        api = FakeApi([pr(REVIEWED, "unstable")], {REVIEWED: [run("CodeFactor", CODEFACTOR)]}, [0])
        api.suite_list = [JOBLESS_FAIL, mp.Suite("codefactor-io", "completed", "success", 1)]
        return api

    def test_unstable_bot_pr_with_a_jobless_failed_workflow_stops_by_default(self) -> None:
        api = self.unstable_bot_pr()
        ok, text = self.go(api)
        self.assertFalse(ok)
        self.assertIn("--allow-jobless-failures", text)
        self.assertEqual(api.calls, [])

    def test_unstable_bot_pr_merges_pinned_with_allow_jobless_failures_and_warns(self) -> None:
        api = self.unstable_bot_pr()
        out = io.StringIO()
        opts = mp.Options(allow_jobless=True)
        ok = mp.run_pr(api, "o/r", 7, REVIEWED, opts, sleep=lambda s: None, clock=lambda: 0.0, out=out)
        self.assertTrue(ok)
        self.assertEqual(api.calls, [("merge", 7, REVIEWED)])
        self.assertIn("WARN o/r#7: check suite github-actions completed/failure", out.getvalue())
        self.assertIn("MERGED o/r#7", out.getvalue())

    def test_queued_app_suite_without_runs_only_warns(self) -> None:
        api = FakeApi([pr(REVIEWED, "unstable")], {REVIEWED: [run("CodeFactor", CODEFACTOR)]}, [0])
        api.suite_list = [mp.Suite("cirrus-ci", "queued", None, 0)]
        ok, text = self.go(api)
        self.assertTrue(ok)
        self.assertIn("WARN", text)

    def test_update_that_is_not_a_merge_of_the_reviewed_head_stops(self) -> None:
        prs = [pr(REVIEWED, "behind")] * 3 + [pr(UPDATED, "clean")]
        api = FakeApi(prs, {REVIEWED: [run("CodeFactor", CODEFACTOR)]}, [1, 0])
        api.parent_map = {UPDATED: ["d" * 40]}
        ok, text = self.go(api)
        self.assertFalse(ok)
        self.assertIn("not an update of the reviewed head", text)
        self.assertEqual(api.calls, [("update", 7, REVIEWED)])

    def test_behind_pr_is_updated_then_merged_at_the_new_head(self) -> None:
        prs = [pr(REVIEWED, "behind")] * 3 + [pr(UPDATED, "clean")]  # 2 pre-loop reads, then the loop
        runs = {REVIEWED: [run("CodeFactor", CODEFACTOR)], UPDATED: [run("CodeFactor", CODEFACTOR)]}
        api = FakeApi(prs, runs, [1, 0])
        ok, _ = self.go(api)
        self.assertTrue(ok)
        self.assertEqual(api.calls, [("update", 7, REVIEWED), ("merge", 7, UPDATED)])

    def test_dry_run_never_updates_or_merges(self) -> None:
        for merge_state, behind, word in (("clean", [0], "would merge"), ("behind", [1], "would update")):
            api = FakeApi([pr(REVIEWED, merge_state)], {REVIEWED: [run("CodeFactor", CODEFACTOR)]}, behind)
            out = io.StringIO()
            opts = mp.Options(dry_run=True)
            ok = mp.run_pr(api, "o/r", 7, REVIEWED, opts, sleep=lambda s: None, clock=lambda: 0.0, out=out)
            self.assertTrue(ok)
            self.assertEqual(api.calls, [])
            self.assertIn(word, out.getvalue())

    def test_head_moving_without_an_update_stops(self) -> None:
        api = FakeApi([pr(REVIEWED), pr(REVIEWED), pr(UPDATED)], {REVIEWED: [run("CodeFactor", CODEFACTOR)]}, [0])
        ok, text = self.go(api)
        self.assertFalse(ok)
        self.assertIn("STOP", text)
        self.assertEqual(api.calls, [])

    def test_checks_never_completing_stop_at_the_deadline(self) -> None:
        api = FakeApi([pr(REVIEWED)], {REVIEWED: []}, [0])
        api.required = lambda base: ({("CodeFactor", CODEFACTOR)}, True)  # type: ignore[method-assign]
        ticks = iter(range(0, 10**6, 600))
        out = io.StringIO()
        ok = mp.run_pr(api, "o/r", 7, REVIEWED, mp.Options(), sleep=lambda s: None, clock=lambda: next(ticks), out=out)
        self.assertFalse(ok)
        self.assertIn("CodeFactor", out.getvalue())
        self.assertEqual(api.calls, [])


class ParseArgs(unittest.TestCase):
    def test_pairs_and_flags(self) -> None:
        argv = ["o/r", "5:" + REVIEWED, "--trust", "me", "--require-check", "ci/25603", "--dry-run"]
        repo, pairs, opts = mp.parse_args(argv)
        self.assertTrue(opts.dry_run)
        self.assertFalse(opts.allow_jobless)
        self.assertEqual((repo, pairs), ("o/r", [(5, REVIEWED)]))
        self.assertIn("me", opts.trusted)
        self.assertEqual(opts.require, {("ci", 25603)})

    def test_short_sha_is_rejected(self) -> None:
        with self.assertRaises(SystemExit):
            mp.parse_args(["o/r", "5:abc123"])


if __name__ == "__main__":
    unittest.main()
