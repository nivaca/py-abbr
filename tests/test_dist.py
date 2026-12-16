# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Pruebas de la copia a dist/ del .tar.gz y del .zip (build_rpm.keep_in_dist) y de la
lista de archivos que llevan los paquetes (build_rpm.source_files)."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import build_rpm  # noqa: E402


class KeepInDist(unittest.TestCase):
    def test_newest_replaces_older(self):
        """dist/ keeps the newest tarball and zip; the RPM and other kinds stay."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dist = root / "dist"
            dist.mkdir()
            for name in ("py-abbr-1.0.tar.gz", "py-abbr-1.0.zip",
                         "py-abbr-1.0-1.fc45.noarch.rpm"):
                (dist / name).write_text("old")
            out = root / "build"
            out.mkdir()
            for name in ("py-abbr-2.0.tar.gz", "py-abbr-2.0.zip"):
                (out / name).write_text("new")
            build_rpm.keep_in_dist(out / "py-abbr-2.0.tar.gz", "py-abbr-*.tar.gz", root)
            build_rpm.keep_in_dist(out / "py-abbr-2.0.zip", "py-abbr-*.zip", root)
            self.assertEqual(sorted(p.name for p in dist.iterdir()),
                             ["py-abbr-1.0-1.fc45.noarch.rpm", "py-abbr-2.0.tar.gz",
                              "py-abbr-2.0.zip"])
            self.assertEqual((dist / "py-abbr-2.0.zip").read_text(), "new")

    def test_several_rpms_at_once(self):
        """The RPMs of one build replace the older ones together (and no .src.rpm stays)."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dist = root / "dist"
            dist.mkdir()
            for name in ("py-abbr-1.0-1.fc45.noarch.rpm", "py-abbr-1.0-1.fc45.src.rpm",
                         "py-abbr-1.0.zip"):
                (dist / name).write_text("old")
            made = [root / "py-abbr-2.0-1.fc45.noarch.rpm", root / "py-abbr-doc-2.0-1.noarch.rpm"]
            for f in made:
                f.write_text("new")
            build_rpm.keep_in_dist(made, "py-abbr-*.rpm", root)
            self.assertEqual(sorted(p.name for p in dist.iterdir()),
                             ["py-abbr-1.0.zip", "py-abbr-2.0-1.fc45.noarch.rpm",
                              "py-abbr-doc-2.0-1.noarch.rpm"])


@unittest.skipUnless(shutil.which("git"), "needs git")
class SourceFiles(unittest.TestCase):
    def test_names_that_are_not_ascii(self):
        """A file like docs/DESCRIPCIÓN_es.md goes into the packages too."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / "docs").mkdir()
            for name in ("docs/DESCRIPCIÓN_es.md", "docs/DESCRIPTION.md", "py_abbr.py"):
                (root / name).write_text("x")
            # Lo que se ignora o se compila no entra
            (root / "build").mkdir()
            (root / "build" / "out.txt").write_text("x")
            self.assertEqual(build_rpm.source_files(root),
                             ["docs/DESCRIPCIÓN_es.md", "docs/DESCRIPTION.md", "py_abbr.py"])


    def test_a_private_key_stops_every_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / "py_abbr.py").write_text("x")
            # (el encabezado se arma aquí: escrito entero, este archivo mismo no se empaquetaría)
            (root / "key.asc").write_text("-----BEGIN PGP " + "PRIVATE KEY BLOCK-----\n")
            with self.assertRaises(SystemExit) as stop:
                build_rpm.source_files(root)
            self.assertIn("key.asc", str(stop.exception))


class Versions(unittest.TestCase):
    def test_pyproject_says_the_same_version(self):
        """pyproject.toml (for uv) and __version__ in py_abbr.py (for the RPM) agree."""
        import tomllib

        root = Path(__file__).resolve().parent.parent
        project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
        self.assertEqual(project["version"], build_rpm.version())
        self.assertEqual(project["requires-python"], ">=3.14")


if __name__ == "__main__":
    unittest.main()
