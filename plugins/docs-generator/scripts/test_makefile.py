"""Tests for the plugin Makefile and the hook hint with awkward paths.

Stdlib unittest; run: python3 -m unittest discover -s plugins/docs-generator/scripts
pandoc and claude are stand-ins that record their arguments.
"""

import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

PLUGIN = pathlib.Path(__file__).resolve().parents[1]
PLUGIN_DIRS = (
    "plain",
    "two  spaces",
    "o'brien",
    'dou"ble',
    "sub$(touch pwned)shell",
    "back`touch pwned`tick",
    "a$b;c&d",
)
STUB = """#!/usr/bin/env python3
import json, os, sys
with open(os.environ["CALLS"], "a") as f:
    f.write(json.dumps([os.path.basename(sys.argv[0]), *sys.argv[1:]]) + "\\n")
"""


class PluginCase(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        self.project = self.root / "project"
        self.project.mkdir()
        self.bin = self.root / "bin"
        self.bin.mkdir()
        for name in ("pandoc", "claude"):
            stub = self.bin / name
            stub.write_text(STUB)
            stub.chmod(0o755)
        self.calls_file = self.root / "calls"
        self.env = {**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}", "CALLS": str(self.calls_file)}
        for name in ("MAKEFLAGS", "MAKELEVEL", "MFLAGS"):
            self.env.pop(name, None)

    def plugin(self, folder: str = "plain") -> pathlib.Path:
        target = self.root / "plugins" / folder
        shutil.copytree(PLUGIN, target)
        return target

    def make(self, plugin: pathlib.Path, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["make", "-f", f"{plugin}/Makefile", *args],
            cwd=self.project,
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )

    def calls(self) -> list[list[str]]:
        return (
            [json.loads(line) for line in self.calls_file.read_text().splitlines()] if self.calls_file.exists() else []
        )

    def chapters(self, folder: str) -> None:
        (self.project / folder).mkdir(parents=True)
        for name in ("01_intro.md", "05_impl.md", "10_appendix.md"):
            (self.project / folder / name).write_text("# x\n")


class PluginPath(PluginCase):
    def test_writeup_builds_from_any_plugin_folder(self) -> None:
        self.chapters("docs/topic")
        for folder in PLUGIN_DIRS:
            with self.subTest(folder):
                self.calls_file.unlink(missing_ok=True)
                plugin = self.plugin(folder)
                done = self.make(plugin, "writeup", "WRITEUP_DIR=docs/topic")
                self.assertEqual(done.returncode, 0, done.stderr)
                [call] = self.calls()
                self.assertEqual(
                    call[:4], ["pandoc", *(f"docs/topic/{n}" for n in ("01_intro.md", "05_impl.md", "10_appendix.md"))]
                )
                self.assertIn(f"--csl={plugin}/scripts/writeup/citation-styles/ieee.csl", call)
                self.assertEqual(list(self.root.rglob("pwned")), [])

    def test_help_targets_work_from_any_plugin_folder(self) -> None:
        for folder in PLUGIN_DIRS:
            plugin = self.plugin(folder)
            for args, text in (
                (["pandoc_run", "HELP=1"], "Usage: run-pandoc.sh"),
                (["setup_pdf_converter", "HELP=1"], "Usage"),
                (["help"], "writeup_generate"),
            ):
                with self.subTest(folder=folder, args=args):
                    done = self.make(plugin, *args)
                    self.assertEqual(done.returncode, 0, done.stderr)
                    self.assertIn(text, done.stdout)

    def test_hook_hint_is_a_command_that_runs_as_printed(self) -> None:
        for name in ("bash", "env", "make", "dirname", "awk"):
            (self.bin / name).symlink_to(str(shutil.which(name)))
        (self.bin / "pandoc").unlink()
        for folder in PLUGIN_DIRS:
            with self.subTest(folder):
                plugin = self.plugin(folder)
                hint = subprocess.run(
                    ["bash", f"{plugin}/hooks/scripts/check-prerequisites.sh"],
                    env={"PATH": str(self.bin), "CLAUDE_PLUGIN_ROOT": str(plugin)},
                    cwd=self.project,
                    capture_output=True,
                    text=True,
                    check=True,
                ).stdout
                command = hint.split("To enable PDF: ", 1)[1].strip()
                done = subprocess.run(
                    ["bash", "-c", f"{command} HELP=1"],
                    cwd=self.project,
                    env=self.env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertIn("Usage", done.stdout)
                self.assertEqual(list(self.root.rglob("pwned")), [])


class Writeup(PluginCase):
    def test_writeup_dir_with_a_space(self) -> None:
        self.chapters("docs/my topic")
        done = self.make(self.plugin(), "writeup", "WRITEUP_DIR=docs/my topic")
        self.assertEqual(done.returncode, 0, done.stderr)
        [call] = self.calls()
        self.assertEqual(call[1], "docs/my topic/01_intro.md")
        self.assertIn("docs/my topic/writeup.pdf", call)

    def test_no_chapters_is_an_error(self) -> None:
        done = self.make(self.plugin(), "writeup", "WRITEUP_DIR=docs/none")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("no chapters in docs/none", done.stderr)
        self.assertEqual(self.calls(), [])

    def diagram(self, recipe: str) -> None:
        self.chapters("docs/topic")
        (self.project / "docs/arch_vis").mkdir()
        (self.project / "docs/arch_vis/a.puml").write_text("@startuml\n@enduml\n")
        (self.project / "Makefile").write_text(f"plantuml_render:\n\t{recipe}\n")

    def test_failed_diagram_stops_the_build(self) -> None:
        self.diagram("exit 3")
        done = self.make(self.plugin(), "writeup", "WRITEUP_DIR=docs/topic")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("SKIP_PUML=1", done.stderr)
        self.assertEqual(self.calls(), [])

    def test_rendered_or_skipped_diagram_builds(self) -> None:
        self.diagram('test "$(INPUT_FILE)" = docs/arch_vis/a.puml')
        plugin = self.plugin()
        self.assertEqual(self.make(plugin, "writeup", "WRITEUP_DIR=docs/topic").returncode, 0)
        (self.project / "Makefile").unlink()
        self.assertEqual(self.make(plugin, "writeup", "WRITEUP_DIR=docs/topic", "SKIP_PUML=1").returncode, 0)
        self.assertEqual(len(self.calls()), 2)

    def test_generate_names_the_topic(self) -> None:
        self.chapters("docs/my notes/topic")
        done = self.make(self.plugin(), "writeup_generate", "WRITEUP_DIR=docs/my notes/topic")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stderr, "")
        [call] = self.calls()
        self.assertTrue(call[2].startswith("/generating-writeup topic IEEE -- "), call[2])


if __name__ == "__main__":
    unittest.main()
