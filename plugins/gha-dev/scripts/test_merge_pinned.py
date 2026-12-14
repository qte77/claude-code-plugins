"""Tests for merge-pinned.py (stdlib unittest; run: python3 -m unittest discover -s plugins/gha-dev/scripts)."""

import importlib.util
import io
import json
import pathlib
import subprocess
import unittest
from typing import Any

_SPEC = importlib.util.spec_from_file_location("merge_pinned", pathlib.Path(__file__).with_name("merge-pinned.py"))
assert _SPEC is not None and _SPEC.loader is not None
mp = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(mp)

REVIEWED = "a" * 40
UPDATED = "b" * 40
BASE_TIP = "d" * 40
CODEFACTOR = 25603
ACTIONS = 15368
DIFF = "diff --git a/x b/x\nindex 1111111..2222222 100644\n--- a/x\n+++ b/x\n@@ -1,3 +1,3 @@\n ctx\n-old\n+new\n"


GOOD_ADD = "+      - run: echo ok\n"
CR_ADD = "+      - run: echo ok\r      - run: echo EVIL\n"
CR_DIFF_BYTES = (
    b"diff --git a/old.yaml b/evil.yaml\nindex 1111111..2222222 100644\n--- a/old.yaml\n+++ b/evil.yaml\n"
    b"@@ -1,3 +1,4 @@\n jobs:\n   a:\n     steps:\n+      - run: echo ok\r      - run: echo EVIL\n"
)


def run(name: str, app: int | None = ACTIONS, status: str = "completed", conclusion: str | None = "success") -> Any:
    return mp.Run(name=name, app_id=app, status=status, conclusion=conclusion)


def file_diff(path: str, body: str, header: str = "index 1111111..2222222 100644\n") -> str:
    return f"diff --git a/{path} b/{path}\n{header}--- a/{path}\n+++ b/{path}\n@@ -1,3 +1,3 @@\n{body}"


class DiffSignature(unittest.TestCase):
    def same(self, a: str, b: str) -> bool:
        return bool(mp.diff_signature(a) == mp.diff_signature(b))

    def test_hunk_offsets_index_lines_and_context_do_not_matter(self) -> None:
        # After a branch update the base may have shifted lines and changed the same file elsewhere.
        moved = DIFF.replace("@@ -1,3 +1,3 @@", "@@ -9,3 +12,3 @@ def f():").replace("1111111..", "3333333..")
        self.assertTrue(self.same(DIFF, moved.replace(" ctx\n", " other ctx\n")))

    def test_same_line_moved_to_another_file_differs(self) -> None:
        a = file_diff("docs/a.md", "+run: x\n") + file_diff(".github/w.yaml", "+other\n")
        b = file_diff("docs/a.md", "+other\n") + file_diff(".github/w.yaml", "+run: x\n")
        self.assertFalse(self.same(a, b))

    def test_extra_binary_file_differs(self) -> None:
        binary = "diff --git a/i.png b/i.png\nindex 1111111..2222222 100644\nBinary files a/i.png and b/i.png differ\n"
        self.assertFalse(self.same(DIFF, DIFF + binary))

    def test_binary_content_change_differs(self) -> None:
        binary = "diff --git a/i.png b/i.png\nindex 1111111..2222222 100644\nBinary files a/i.png and b/i.png differ\n"
        self.assertFalse(self.same(binary, binary.replace("..2222222", "..4444444")))

    def test_extra_mode_change_differs(self) -> None:
        mode = "diff --git a/s.sh b/s.sh\nold mode 100644\nnew mode 100755\n"
        self.assertFalse(self.same(DIFF, DIFF + mode))

    def test_extra_rename_differs(self) -> None:
        rename = "diff --git a/t.py b/conftest.py\nsimilarity index 100%\nrename from t.py\nrename to conftest.py\n"
        self.assertFalse(self.same(DIFF, DIFF + rename))

    def test_added_lines_that_look_like_headers_count(self) -> None:
        for text in ("-- x", "++ x", "+- x", "-+ x"):
            with self.subTest(text=text):
                self.assertFalse(self.same(DIFF, DIFF + f"+{text}\n"))

    def test_reordering_inside_a_file_differs(self) -> None:
        self.assertFalse(self.same(file_diff("x", "+one\n+two\n"), file_diff("x", "+two\n+one\n")))

    def test_bare_carriage_return_inside_an_added_line_counts(self) -> None:
        self.assertFalse(self.same(file_diff("w.yaml", GOOD_ADD), file_diff("w.yaml", CR_ADD)))

    def test_crlf_and_lf_line_endings_differ(self) -> None:
        crlf = GOOD_ADD.replace("\n", "\r\n")
        self.assertFalse(self.same(file_diff("w.yaml", GOOD_ADD), file_diff("w.yaml", crlf)))

    def test_unprefixed_line_inside_a_hunk_is_refused(self) -> None:
        # "+ok\rEVIL" read in text mode: the payload becomes its own line without a prefix.
        for body in ("+ok\nEVIL\n", "+ok\n\n+more\n"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                mp.diff_signature(file_diff("w.yaml", body))

    def test_malformed_index_line_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            mp.diff_signature(file_diff("x", "+a\n", header="index \n"))


class UpdateOk(unittest.TestCase):
    def test_merge_of_reviewed_head_and_base_commit_is_accepted(self) -> None:
        self.assertTrue(mp.update_ok([REVIEWED, BASE_TIP], REVIEWED, lambda sha: sha == BASE_TIP))

    def test_one_or_three_parents_or_a_foreign_second_parent_is_refused(self) -> None:
        in_base = {BASE_TIP}.__contains__
        self.assertFalse(mp.update_ok([REVIEWED], REVIEWED, in_base))
        self.assertFalse(mp.update_ok([REVIEWED, BASE_TIP, "e" * 40], REVIEWED, in_base))
        self.assertFalse(mp.update_ok([REVIEWED, "e" * 40], REVIEWED, in_base))
        self.assertFalse(mp.update_ok([BASE_TIP, "e" * 40], REVIEWED, in_base))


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


JOBLESS_FAIL = mp.Suite("github-actions", "completed", "failure", 0)
ACTIONS_QUEUED = mp.Suite("github-actions", "queued", None, 0)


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
        # cc-senses-plugin#176: only CodeFactor reported.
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

    def test_unmergeable_pr_stops_before_any_branch_update(self) -> None:
        self.assertEqual(mp.decide(state(behind_by=2, expected=set(), required=set(), runs=[]))[0], "stop")
        self.assertEqual(mp.decide(state(behind_by=2, truncated=True))[0], "stop")

    def test_missing_or_pending_check_waits(self) -> None:
        self.assertEqual(mp.decide(state(runs=[]))[0], "wait")
        pending = [run("CodeFactor", CODEFACTOR, status="in_progress", conclusion=None)]
        self.assertEqual(mp.decide(state(runs=pending))[0], "wait")

    def test_queued_actions_suite_without_runs_waits_but_other_apps_do_not(self) -> None:
        self.assertEqual(mp.decide(state(suites=[ACTIONS_QUEUED]))[0], "wait")
        self.assertEqual(mp.decide(state(suites=[mp.Suite("cirrus-ci", "queued", None, 0)]))[0], "merge")

    def test_jobless_failed_suite_stops_unless_allowed(self) -> None:
        action, why = mp.decide(state(suites=[JOBLESS_FAIL]))
        self.assertEqual(action, "stop")
        self.assertIn("--allow-jobless-failures", why)
        self.assertEqual(mp.decide(state(suites=[JOBLESS_FAIL], allow_jobless=True))[0], "merge")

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


class FakeApi:
    """Scripted GitHub: PR reads and diffs return successive entries; the last one repeats."""

    def __init__(self, prs: list[dict[str, Any]], runs: dict[str, list[Any]], behind: list[int]) -> None:
        self.prs, self.runs_by_sha, self.behind_seq = prs, runs, behind
        self.diffs = [DIFF]
        self.diff_shas: list[str] = []
        self.calls: list[tuple[Any, ...]] = []
        self.suite_list: list[Any] = []
        self.parent_map: dict[str, list[str]] = {UPDATED: [REVIEWED, BASE_TIP]}
        self.base_commits = {BASE_TIP}
        self.merge_result: dict[str, Any] = {"merged": True, "sha": "c" * 40}

    def pr(self, n: int) -> dict[str, Any]:
        return self.prs.pop(0) if len(self.prs) > 1 else self.prs[0]

    def commit_messages(self, n: int) -> list[str]:
        return ["chore: bump"]

    def diff(self, base: str, sha: str) -> str:
        self.diff_shas.append(sha)
        return self.diffs.pop(0) if len(self.diffs) > 1 else self.diffs[0]

    def runs(self, sha: str) -> tuple[list[Any], bool]:
        return self.runs_by_sha.get(sha, []), False

    def suites(self, sha: str) -> list[Any]:
        return self.suite_list

    def parents(self, sha: str) -> list[str]:
        return self.parent_map.get(sha, [])

    def in_base(self, base: str, sha: str) -> bool:
        return sha in self.base_commits

    def required(self, base: str) -> tuple[set[tuple[str, int | None]], bool]:
        return {("CodeFactor", CODEFACTOR)}, True

    def behind_by(self, base: str, sha: str) -> int:
        return self.behind_seq.pop(0) if len(self.behind_seq) > 1 else self.behind_seq[0]

    def update_branch(self, n: int, sha: str) -> None:
        self.calls.append(("update", n, sha))

    def merge(self, n: int, sha: str) -> dict[str, Any]:
        self.calls.append(("merge", n, sha))
        return self.merge_result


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


GREEN_BOTH = {REVIEWED: [run("CodeFactor", CODEFACTOR)], UPDATED: [run("CodeFactor", CODEFACTOR)]}


def behind_then_updated(*after: dict[str, Any]) -> FakeApi:
    """2 pre-loop reads and one loop read at the reviewed head (behind), then the given PR reads."""
    return FakeApi([pr(REVIEWED, "behind")] * 3 + list(after or [pr(UPDATED)]), dict(GREEN_BOTH), [1, 0])


class RunPr(unittest.TestCase):
    def go(self, api: FakeApi, **opts: Any) -> tuple[bool, str]:
        out = io.StringIO()
        ok = mp.run_pr(api, "o/r", 7, REVIEWED, mp.Options(**opts), sleep=lambda s: None, clock=lambda: 0.0, out=out)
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
        ok, text = self.go(api, allow_jobless=True)
        self.assertTrue(ok)
        self.assertEqual(api.calls, [("merge", 7, REVIEWED)])
        self.assertIn("WARN o/r#7: check suite github-actions completed/failure", text)
        self.assertIn("MERGED o/r#7", text)

    def test_queued_app_suite_without_runs_only_warns(self) -> None:
        api = FakeApi([pr(REVIEWED, "unstable")], {REVIEWED: [run("CodeFactor", CODEFACTOR)]}, [0])
        api.suite_list = [mp.Suite("cirrus-ci", "queued", None, 0)]
        ok, text = self.go(api)
        self.assertTrue(ok)
        self.assertIn("WARN", text)

    def test_queued_actions_suite_is_waited_for_until_the_deadline(self) -> None:
        api = FakeApi([pr(REVIEWED)], {REVIEWED: [run("CodeFactor", CODEFACTOR)]}, [0])
        api.suite_list = [ACTIONS_QUEUED]
        ticks = iter(range(0, 10**6, 600))
        out = io.StringIO()
        ok = mp.run_pr(api, "o/r", 7, REVIEWED, mp.Options(), sleep=lambda s: None, clock=lambda: next(ticks), out=out)
        self.assertFalse(ok)
        self.assertIn("timed out", out.getvalue())
        self.assertEqual(api.calls, [])

    def test_behind_pr_is_updated_then_merged_at_the_new_head(self) -> None:
        api = behind_then_updated()
        ok, _ = self.go(api)
        self.assertTrue(ok)
        self.assertEqual(api.calls, [("update", 7, REVIEWED), ("merge", 7, UPDATED)])

    def test_update_that_is_not_a_merge_of_the_reviewed_head_stops(self) -> None:
        api = behind_then_updated()
        api.parent_map = {UPDATED: [BASE_TIP]}
        ok, text = self.go(api)
        self.assertFalse(ok)
        self.assertIn("not a merge of the reviewed head", text)
        self.assertEqual(api.calls, [("update", 7, REVIEWED)])

    def test_update_whose_other_parent_is_not_in_the_base_stops(self) -> None:
        api = behind_then_updated()
        api.parent_map = {UPDATED: [REVIEWED, "e" * 40]}
        ok, text = self.go(api)
        self.assertFalse(ok)
        self.assertEqual(api.calls, [("update", 7, REVIEWED)])

    def test_diffs_are_read_at_the_pinned_heads(self) -> None:
        api = behind_then_updated()
        ok, _ = self.go(api)
        self.assertTrue(ok)
        self.assertEqual(api.diff_shas[0], REVIEWED)
        self.assertEqual(set(api.diff_shas[1:]), {UPDATED})

    def test_crafted_merge_hiding_a_line_behind_a_bare_cr_stops(self) -> None:
        api = behind_then_updated()
        api.diffs = [file_diff("w.yaml", GOOD_ADD), file_diff("w.yaml", CR_ADD)]
        ok, text = self.go(api)
        self.assertFalse(ok)
        self.assertIn("changed lines differ", text)
        self.assertNotIn("merge", [c[0] for c in api.calls])

    def test_crafted_merge_with_right_parents_but_a_different_diff_stops(self) -> None:
        api = behind_then_updated()
        api.diffs = [DIFF, DIFF + file_diff(".github/w.yaml", "+run: evil\n")]
        ok, text = self.go(api)
        self.assertFalse(ok)
        self.assertIn("changed lines differ", text)
        self.assertEqual(api.calls, [("update", 7, REVIEWED)])

    def test_second_head_move_after_the_update_stops(self) -> None:
        api = behind_then_updated(pr(UPDATED, "blocked"), pr("f" * 40))
        api.parent_map["f" * 40] = [UPDATED, BASE_TIP]
        ok, text = self.go(api)
        self.assertFalse(ok)
        self.assertIn("without an update by this lane", text)
        self.assertEqual(api.calls, [("update", 7, REVIEWED)])

    def test_head_moving_just_before_the_merge_stops(self) -> None:
        api = FakeApi([pr(REVIEWED), pr(REVIEWED), pr(REVIEWED), pr(UPDATED)], dict(GREEN_BOTH), [0])
        ok, text = self.go(api)
        self.assertFalse(ok)
        self.assertIn("just before the merge", text)
        self.assertEqual(api.calls, [])

    def test_base_branch_changed_before_the_merge_stops(self) -> None:
        retargeted = pr(REVIEWED)
        retargeted["base"] = {"ref": "release"}
        api = FakeApi([pr(REVIEWED), pr(REVIEWED), pr(REVIEWED), retargeted], dict(GREEN_BOTH), [0])
        ok, text = self.go(api)
        self.assertFalse(ok)
        self.assertIn("base branch changed", text)
        self.assertEqual(api.calls, [])

    def test_refused_merge_stops(self) -> None:
        api = FakeApi([pr(REVIEWED)], {REVIEWED: [run("CodeFactor", CODEFACTOR)]}, [0])
        api.merge_result = {"merged": False, "message": "Head branch was modified"}
        ok, text = self.go(api)
        self.assertFalse(ok)
        self.assertIn("merge refused", text)

    def test_dry_run_never_updates_or_merges(self) -> None:
        for merge_state, behind, word in (("clean", [0], "would merge"), ("behind", [1], "would update")):
            api = FakeApi([pr(REVIEWED, merge_state)], {REVIEWED: [run("CodeFactor", CODEFACTOR)]}, behind)
            ok, text = self.go(api, dry_run=True)
            self.assertTrue(ok)
            self.assertEqual(api.calls, [])
            self.assertIn(word, text)

    def test_head_moving_without_an_update_stops(self) -> None:
        api = FakeApi([pr(REVIEWED), pr(REVIEWED), pr(UPDATED)], {REVIEWED: [run("CodeFactor", CODEFACTOR)]}, [0])
        ok, text = self.go(api)
        self.assertFalse(ok)
        self.assertIn("STOP", text)
        self.assertEqual(api.calls, [])

    def test_checks_never_completing_stop_at_the_deadline(self) -> None:
        api = FakeApi([pr(REVIEWED)], {REVIEWED: []}, [0])
        ticks = iter(range(0, 10**6, 600))
        out = io.StringIO()
        ok = mp.run_pr(api, "o/r", 7, REVIEWED, mp.Options(), sleep=lambda s: None, clock=lambda: next(ticks), out=out)
        self.assertFalse(ok)
        self.assertIn("CodeFactor", out.getvalue())
        self.assertEqual(api.calls, [])


class GhApiCalls(unittest.TestCase):
    """The writes and paging of the real client, with gh replaced by a recorder."""

    def api(self, *replies: Any) -> tuple[Any, list[list[str]]]:
        seen: list[list[str]] = []
        queue = list(replies)

        def runner(argv: list[str], **kw: Any) -> subprocess.CompletedProcess[bytes]:
            seen.append(argv)
            self.assertNotIn("text", kw)  # bytes in, so no newline translation
            reply = queue.pop(0)
            body = reply if isinstance(reply, bytes) else json.dumps(reply).encode()
            return subprocess.CompletedProcess(argv, 0, body, b"")

        return mp.GhApi("o/r", runner=runner), seen

    def test_update_is_pinned_to_the_expected_head(self) -> None:
        api, seen = self.api({})
        api.update_branch(7, REVIEWED)
        self.assertIn("repos/o/r/pulls/7/update-branch", seen[0])
        self.assertIn(f"expected_head_sha={REVIEWED}", seen[0])

    def test_merge_is_a_squash_pinned_to_the_head(self) -> None:
        api, seen = self.api({"merged": True, "sha": "c" * 40})
        api.merge(7, UPDATED)
        self.assertIn(f"sha={UPDATED}", seen[0])
        self.assertIn("merge_method=squash", seen[0])

    def test_check_lists_longer_than_one_page_are_flagged(self) -> None:
        checks = {
            "total_count": 101,
            "check_runs": [{"name": "x", "app": {"id": 1}, "status": "completed", "conclusion": "success"}],
        }
        api, _ = self.api(checks, {"total_count": 0, "statuses": []})
        self.assertTrue(api.runs(REVIEWED)[1])

    def test_a_full_page_of_branch_rules_is_refused(self) -> None:
        api, _ = self.api([{"type": "pull_request"}] * 100, {})
        with self.assertRaises(RuntimeError):
            api.required("main")

    def test_diff_is_the_compare_diff_at_the_sha_with_a_bare_cr_kept(self) -> None:
        api, seen = self.api(CR_DIFF_BYTES)
        diff = api.diff("main", UPDATED)
        self.assertIn(f"repos/o/r/compare/main...{UPDATED}", seen[0])
        self.assertIn("Accept: application/vnd.github.diff", seen[0])
        self.assertIn("echo ok\r      - run: echo EVIL", diff)

    def test_a_read_that_is_not_json_is_an_error_main_stops_on(self) -> None:
        api, _ = self.api(b"<html>error</html>")
        with self.assertRaises(ValueError):  # main() reports ValueError as STOP
            api.pr(7)

    def test_in_base_means_nothing_ahead_of_the_base(self) -> None:
        api, seen = self.api({"ahead_by": 0}, {"ahead_by": 2})
        self.assertTrue(api.in_base("main", BASE_TIP))
        self.assertFalse(api.in_base("main", "e" * 40))
        self.assertIn(f"repos/o/r/compare/main...{BASE_TIP}", seen[0])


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
