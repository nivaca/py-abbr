# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Pruebas de tools/release.py que no publican nada: el orden de los pasos, el envío
atómico y las notas sacadas del registro de cambios."""

import importlib.util
import re
import types
import unittest
from pathlib import Path

import support  # noqa: F401 (antes que los módulos del programa)

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("release", ROOT / "tools" / "release.py")
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


def args(**values) -> types.SimpleNamespace:
    """The options of the command line, all off but values."""
    names = ("working_tree", "publish", "notes_file", "no_tests", "no_uv", "no_appimage",
             "flatpak", "no_copr", "no_zenodo", "zenodo_draft", "dry_run", "yes")
    return types.SimpleNamespace(**{n: values.get(n, False) for n in names})


class Steps(unittest.TestCase):
    def build_steps(self, **values) -> list[str]:
        r = release.Release(args(**values))
        r.build()
        return [what for what, _ in r.steps]

    def test_no_flatpak_unless_asked(self):
        """A release makes no Flatpak by default; --flatpak adds it."""
        self.assertFalse([s for s in self.build_steps() if "Flatpak" in s])
        self.assertTrue([s for s in self.build_steps(flatpak=True) if "Flatpak" in s])
        self.assertNotIn("--no-flatpak", Path(release.__file__).read_text())

    def publish_steps(self, **values) -> list[str]:
        r = release.Release(args(publish=True, **values))
        r.publish()
        return [what for what, _ in r.steps]

    def test_order_of_publishing(self):
        """Copr first; the deposit for Zenodo is checked before anything is pushed; then
        GitHub, and the upload to Zenodo last."""
        steps = self.publish_steps()
        where = {key: next(i for i, s in enumerate(steps) if s.startswith(key))
                 for key in ("Copr", "Tag", "Zenodo: collect", "Push", "GitHub",
                             "Zenodo: upload", "Delete")}
        self.assertEqual(sorted(where, key=where.get),
                         ["Copr", "Tag", "Zenodo: collect", "Push", "GitHub",
                          "Zenodo: upload", "Delete"])

    def test_without_copr_or_zenodo(self):
        steps = self.publish_steps(no_copr=True, no_zenodo=True)
        self.assertFalse([s for s in steps if s.startswith(("Copr", "Zenodo"))])
        self.assertTrue(steps[0].startswith("Tag"))

    def test_push_is_atomic(self):
        """main and the tag go in one push: both reach GitHub, or neither."""
        r = release.Release(args(publish=True, no_copr=True, no_zenodo=True))
        r.publish()
        r.head = "1234abcd" * 5  # the commit that was built
        sent = []
        originals = release.sh, release.read
        release.sh = lambda *cmd, **kw: sent.append(cmd)
        release.read = lambda *cmd: r.head if cmd[-1] == "HEAD" else ""
        try:
            dict(r.steps)[next(s for s, _ in r.steps if s.startswith("Push"))]()
        finally:
            release.sh, release.read = originals
        # the commit built and tested, not whatever main is at that moment
        self.assertEqual(sent, [("git", "push", "--atomic", "origin",
                                 f"{r.head}:refs/heads/main", r.tag)])

    def test_a_new_commit_stops_it(self):
        """Another commit after the build (from another window): nothing is tagged or
        pushed, since it would go out untested."""
        r = release.Release(args(publish=True, no_copr=True, no_zenodo=True))
        r.publish()
        r.head = "1234abcd" * 5
        sent = []
        originals = release.sh, release.read
        release.sh = lambda *cmd, **kw: sent.append(cmd)
        release.read = lambda *cmd: "99999999" * 5 if cmd[-1] == "HEAD" else ""
        try:
            for name in ("Tag", "Push"):
                with self.subTest(name), self.assertRaises(SystemExit):
                    dict(r.steps)[next(s for s, _ in r.steps if s.startswith(name))]()
        finally:
            release.sh, release.read = originals
        self.assertEqual(sent, [])

    def test_a_new_file_stops_it(self):
        """A file that appeared during the build went into the packages (they take the
        untracked files too, for --working-tree): nothing is tagged."""
        r = release.Release(args(publish=True, no_copr=True, no_zenodo=True))
        r.publish()
        r.head = "1234abcd" * 5
        originals = release.sh, release.read
        release.sh = lambda *cmd, **kw: self.fail(f"ran {cmd}")
        release.read = lambda *cmd: r.head if cmd[-1] == "HEAD" else "?? secret-notes.txt"
        try:
            with self.assertRaises(SystemExit):
                dict(r.steps)[next(s for s, _ in r.steps if s.startswith("Tag"))]()
        finally:
            release.sh, release.read = originals


class Notes(unittest.TestCase):
    def test_notes_of_a_version(self):
        """The section of one version in CHANGELOG.md, without its heading or the next."""
        text = (ROOT / "CHANGELOG.md").read_text()
        version = re.search(r"^## (\d+\.\d+\.\d+)", text, re.M)[1]  # la más nueva publicada
        notes = release.changelog_notes(version)
        self.assertTrue(notes)
        self.assertNotIn("\n## ", notes)
        self.assertFalse(notes.startswith("## "))
        self.assertEqual(release.changelog_notes("0.0.0"), "")


if __name__ == "__main__":
    unittest.main()
