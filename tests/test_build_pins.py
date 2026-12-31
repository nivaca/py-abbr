# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Pruebas de lo que la AppImage baja para construirse: cada cosa con su versión y su
suma SHA-256 fijas, la imagen del contenedor por su resumen, las partes compiladas sin
enlaces que salgan de su carpeta, y los tokens fuera del entorno de la construcción. No
se descarga nada."""

import hashlib
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

import support  # noqa: F401 (antes que los módulos del programa)

ROOT = Path(__file__).resolve().parent.parent


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Pins(unittest.TestCase):
    def setUp(self):
        self.ba = load(ROOT / "tools" / "bundle-appimage.py", "bundle_appimage_pins")

    def test_every_download_is_pinned(self):
        # a "continuous" release changes under the same name: a fixed tag and its sum
        for pin in (self.ba.APPIMAGETOOL, self.ba.RUNTIME, self.ba.PYTHON_APPIMAGE):
            self.assertTrue(pin.url.startswith("https://github.com/"), pin.url)
            self.assertNotIn("continuous", pin.url)
            self.assertRegex(pin.sha256, r"^[0-9a-f]{64}$")
        self.assertRegex(self.ba.BUILDER_IMAGE, r"@sha256:[0-9a-f]{64}$")

    def test_a_download_with_another_sum_stops(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tool.AppImage"
            path.write_bytes(b"what was cached")
            good = hashlib.sha256(b"what was cached").hexdigest()
            self.assertEqual(self.ba.download("https://x.invalid/t", path, good), path)
            # a cached copy that no longer matches: deleted, then fetched again (here the
            # fetch is not possible, so it stops); nothing is ever run without the sum
            fetched = []
            self.ba.fetch = lambda url, dest: fetched.append(url) or dest.write_bytes(b"evil")
            with self.assertRaises(OSError):
                self.ba.download("https://x.invalid/t", path, "0" * 64)
            self.assertEqual(fetched, ["https://x.invalid/t"])
            self.assertFalse(path.exists())

    def test_compiled_parts_keep_their_links_inside(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dest = Path(tmp) / "lib", Path(tmp) / "out"
            src.mkdir()
            (src / "libgirepository-2.0.so.0.8").write_bytes(b"ELF")
            (src / "libgirepository-2.0.so.0").symlink_to("libgirepository-2.0.so.0.8")
            self.ba.copy_parts(src, dest)
            self.assertTrue((dest / "libgirepository-2.0.so.0").is_symlink())
            # a link out of the folder (written by the container): refused, not followed
            (src / "stolen").symlink_to(Path.home() / ".ssh" / "id_ed25519")
            with self.assertRaises(OSError):
                self.ba.copy_parts(src, Path(tmp) / "out2")


class Tokens(unittest.TestCase):
    def test_the_build_gets_no_tokens(self):
        # the tests, the container and appimagetool run with an environment without them
        release = load(ROOT / "tools" / "release.py", "release_tokens")
        env = {"PATH": "/usr/bin", "HOME": "/h", "GITHUB_TOKEN": "g", "GH_TOKEN": "h",
               "ZENODO_TOKEN": "z", "ZENODO_SANDBOX_TOKEN": "s", "COPR_TOKEN": "c",
               "SIGNING_KEY": "k"}
        self.assertEqual(release.build_env(env), {"PATH": "/usr/bin", "HOME": "/h",
                                                  "SIGNING_KEY": "k"})
        ba = load(ROOT / "tools" / "bundle-appimage.py", "bundle_appimage_tokens")
        old = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(old)))
        os.environ.update(GITHUB_TOKEN="g", ZENODO_TOKEN="z")
        self.assertFalse({"GITHUB_TOKEN", "ZENODO_TOKEN"} & set(ba.clean_env()))


if __name__ == "__main__":
    unittest.main()
