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
# Names that a project can hold and that make or a shell would run as code.
CODE_NAMES = ("$(shell touch pwned)", "`touch pwned`", '";touch pwned;"', "$(touch pwned)")
PLAIN_NAMES = ("cost$5", "o'brien", "two  spaces (v2)", "a,b;c&d", "über")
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


    def test_relative_plugin_folder_with_a_leading_dash(self) -> None:
        # make -f -plug/Makefile: dirname and cd must not read the folder as an option, and the project's own
        # scripts/writeup/run-pandoc.sh must not stand in for the plugin's.
        self.chapters("docs/topic")
        shutil.copytree(PLUGIN, self.project / "-plug")
        own = self.project / "scripts/writeup/run-pandoc.sh"
        own.parent.mkdir(parents=True)
        own.write_text("#!/bin/sh\ntouch project-script-ran\n")
        done = self.make(pathlib.Path("-plug"), "writeup", "WRITEUP_DIR=docs/topic")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(list(self.root.rglob("project-script-ran")), [])
        [call] = self.calls()
        self.assertIn(f"--csl={self.project}/-plug/scripts/writeup/citation-styles/ieee.csl", call)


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

    def test_layout_options_reach_pandoc(self) -> None:
        self.chapters("docs/topic")
        options = (
            "TEMPLATE=a b.tex",
            "TOC_TITLE=Inhalt",
            "FOOTER_TEXT=it's $5",
            "TITLE_PAGE=title.tex",
            "LANGUAGE=de-DE",
        )
        done = self.make(self.plugin(), "writeup", "WRITEUP_DIR=docs/topic", *options)
        self.assertEqual(done.returncode, 0, done.stderr)
        [call] = self.calls()
        for text in ("--template=a b.tex", "toc-title=Inhalt", "footer-left=it's $5", "title.tex", "lang=de-DE"):
            self.assertIn(text, call)

    def test_failed_content_stops_the_build(self) -> None:
        self.chapters("docs/topic")
        (self.bin / "claude").write_text("#!/bin/sh\nexit 3\n")
        done = self.make(self.plugin(), "writeup", "WRITEUP_DIR=docs/topic", "SKIP_CONTENT=")
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(self.calls(), [])

    def test_generate_names_the_topic(self) -> None:
        self.chapters("docs/my notes/topic")
        done = self.make(self.plugin(), "writeup_generate", "WRITEUP_DIR=docs/my notes/topic")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stderr, "")
        [call] = self.calls()
        self.assertTrue(call[2].startswith("/generating-writeup topic IEEE -- "), call[2])


class ProjectNames(PluginCase):
    def setUp(self) -> None:
        super().setUp()
        self.target = self.plugin()

    def run_make(self, *args: str) -> subprocess.CompletedProcess[str]:
        """Run one case from a clean state, so that a name fails only for what it did itself."""
        for leftover in (self.calls_file, self.project / "pwned", self.project / "rendered"):
            leftover.unlink(missing_ok=True)
        done = self.make(self.target, *args)
        self.assertEqual(list(self.root.rglob("pwned")), [], "a name ran as code")
        return done

    def test_chapter_names_reach_pandoc_as_they_are(self) -> None:
        for number, name in enumerate(CODE_NAMES + PLAIN_NAMES):
            chapter = f"docs/{number}/01_{name}.md"
            (self.project / chapter).parent.mkdir(parents=True)
            (self.project / chapter).write_text("# x\n")
            with self.subTest(name, target="writeup"):
                done = self.run_make("writeup", f"WRITEUP_DIR=docs/{number}")
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self.calls()[0][:2], ["pandoc", chapter])
            with self.subTest(name, target="pandoc_run"):
                done = self.run_make("pandoc_run", f"INPUT_FILES={chapter}\x1e", f"OUTPUT_FILE={chapter}.pdf")
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self.calls()[0][:4], ["pandoc", chapter, "-o", f"{chapter}.pdf"])

    def test_folder_names_are_taken_as_they_are(self) -> None:
        (self.project / "docs/arch_vis").mkdir(parents=True)
        (self.project / "docs/arch_vis/a.puml").write_text("@startuml\n@enduml\n")
        (self.project / "Makefile").write_text("plantuml_render:\n\t$(file >rendered,$(WRITEUP_DIR))@true\n")
        for name in CODE_NAMES + PLAIN_NAMES:
            folder = f"docs/{name}"
            self.chapters(folder)
            with self.subTest(name):
                done = self.run_make("writeup", f"WRITEUP_DIR={folder}", "SKIP_CONTENT=")
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual((self.project / "rendered").read_text(), f"{folder}\n")
                claude, pandoc = self.calls()
                self.assertTrue(claude[2].startswith(f"/generating-writeup {name} IEEE -- "), claude[2])
                self.assertTrue(claude[2].endswith(f"Target: {folder}"), claude[2])
                self.assertEqual(pandoc[1], f"{folder}/01_intro.md")
                self.assertIn(f"{folder}/writeup.pdf", pandoc)
                self.assertIn(f"--bibliography={folder}/09a_bibliography.bib", pandoc)
                self.assertIn(f"=== Writeup PDF: {folder}/writeup.pdf ===", done.stdout)

    def test_paths_with_a_leading_dash_are_not_options(self) -> None:
        for folder in ("--lua-filter=x", "-topic"):
            with self.subTest(folder):
                done = self.run_make("writeup_generate", f"WRITEUP_DIR={folder}")
                self.assertEqual((done.returncode, done.stderr), (0, ""))
                self.assertTrue(self.calls()[0][2].startswith(f"/generating-writeup {folder} IEEE -- "))
                (self.project / folder / "01_intro.md").write_text("# x\n")
                done = self.run_make("writeup", f"WRITEUP_DIR={folder}")
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self.calls()[0][:3], ["pandoc", f"./{folder}/01_intro.md", "-o"])
        done = self.run_make("pandoc_run", "INPUT_FILES=a.md\x1e-b.md\x1e-\x1e", "OUTPUT_FILE=a.pdf")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.calls()[0][:5], ["pandoc", "a.md", "./-b.md", "./-", "-o"])

    def test_folder_from_the_environment_is_taken_as_it_is(self) -> None:
        self.chapters("docs/$(shell touch pwned)")
        self.env["WRITEUP_DIR"] = "docs/$(shell touch pwned)"
        for makeflags, args in (("", []), ("", ["-e"]), ("e", [])):
            with self.subTest(makeflags=makeflags, args=args):
                self.env["MAKEFLAGS"] = makeflags
                done = self.run_make(*args, "writeup")
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self.calls()[0][1], "docs/$(shell touch pwned)/01_intro.md")

    def test_every_listed_value_is_text_when_the_environment_wins(self) -> None:
        names = self.run_make("--eval=names:; $(info $(TEXT_VALUES)) @:", "names").stdout.split()
        self.assertIn("WRITEUP_DIR", names)
        plain = self.env
        for name in names:
            for makeflags, args in (("", ["-e"]), ("e", [])):
                with self.subTest(name, makeflags=makeflags):
                    self.env = {**plain, "MAKEFLAGS": makeflags, name: "a$(shell touch pwned)b"}
                    done = self.run_make(*args, f"--eval=show:; $(info $({name})) @:", "show")
                    self.assertEqual(done.stdout, "a$(shell touch pwned)b\n", done.stderr)

    def test_environment_beats_a_default_in_the_file_only_with_the_make_option(self) -> None:
        self.env["BIBLIOGRAPHY"] = "refs.bib"
        (self.project / "refs.bib").write_text("")
        for args, used in (([], False), (["-e"], True)):
            with self.subTest(args=args):
                done = self.run_make(*args, "pandoc_run", "INPUT_FILES=a.md\x1e", "OUTPUT_FILE=a.pdf")
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual("--bibliography=refs.bib" in self.calls()[0], used)

    def test_diagram_name_with_code_is_refused(self) -> None:
        self.chapters("docs/topic")
        (self.project / "docs/arch_vis").mkdir()
        (self.project / "Makefile").write_text('plantuml_render:\n\techo "$(INPUT_FILE)" >> rendered\n')
        for name in (*CODE_NAMES, "a&touch pwned&", "a\ntouch pwned\n"):
            diagram = self.project / f"docs/arch_vis/{name}.puml"
            diagram.write_text("@startuml\n@enduml\n")
            with self.subTest(name):
                done = self.run_make("writeup", "WRITEUP_DIR=docs/topic")
                self.assertNotEqual(done.returncode, 0)
                self.assertIn("rename the diagram", done.stderr)
                self.assertEqual(self.calls(), [])
                self.assertFalse((self.project / "rendered").exists())
            diagram.unlink()
        for char in '$`";&|<>\\\t\x01\x7f':
            diagram = self.project / f"docs/arch_vis/a{char}b.puml"
            diagram.write_text("@startuml\n@enduml\n")
            with self.subTest(char=char):
                done = self.run_make("writeup", "WRITEUP_DIR=docs/topic")
                self.assertNotEqual(done.returncode, 0)
                self.assertIn("rename the diagram", done.stderr)
                self.assertIn("SKIP_PUML=1", done.stderr)
                self.assertFalse((self.project / "rendered").exists())
            diagram.unlink()
        (self.project / "docs/arch_vis/Über (v2).puml").write_text("@startuml\n@enduml\n")
        self.assertEqual(self.run_make("writeup", "WRITEUP_DIR=docs/topic").returncode, 0)
        self.assertEqual((self.project / "rendered").read_text(), "docs/arch_vis/Über (v2).puml\n")

    def test_diagram_names_are_checked_before_anything_runs(self) -> None:
        self.chapters("docs/topic")
        diagrams = self.project / "docs/arch_vis"
        diagrams.mkdir()
        (diagrams / "a.plantuml").write_text("@startuml\n@enduml\n")
        (self.project / "Makefile").write_text('plantuml_render:\n\techo "$(INPUT_FILE)" >> rendered\n')
        late = diagrams / "b$x.puml"
        late.write_text("@startuml\n@enduml\n")
        with self.subTest("there from the start"):
            done = self.run_make("writeup", "WRITEUP_DIR=docs/topic", "SKIP_CONTENT=")
            self.assertNotEqual(done.returncode, 0)
            self.assertIn("rename the diagram", done.stderr)
            self.assertEqual(self.calls(), [], "the content step ran")
            self.assertFalse((self.project / "rendered").exists())
        late.unlink()
        with self.subTest("added by the content step"):
            (self.bin / "claude").write_text("#!/bin/sh\necho > 'docs/arch_vis/b$x.puml'\n")
            done = self.run_make("writeup", "WRITEUP_DIR=docs/topic", "SKIP_CONTENT=")
            self.assertTrue(late.exists())
            self.assertNotEqual(done.returncode, 0)
            self.assertIn("rename the diagram", done.stderr)
            self.assertFalse((self.project / "rendered").exists())
        with self.subTest("skipped"):
            done = self.run_make("writeup", "WRITEUP_DIR=docs/topic", "SKIP_PUML=1")
            self.assertEqual(done.returncode, 0, done.stderr)


if __name__ == "__main__":
    unittest.main()
