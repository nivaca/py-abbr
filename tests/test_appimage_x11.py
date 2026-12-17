# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Pruebas de las bibliotecas de X11 que lleva la AppImage: cómo las saca
tools/bundle-appimage.py de los paquetes de Debian, y cómo las carga
packaging/appimage/x11_libs.py (al final del sitecustomize.py de su Python). No se
descarga nada: los paquetes son de mentira."""

import hashlib
import importlib.util
import io
import os
import tarfile
import tempfile
import unittest
from pathlib import Path

import support  # noqa: F401 (antes que los módulos del programa)

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "packaging" / "appimage" / "x11_libs.py"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fake_deb(files: dict, links: dict) -> bytes:
    """A Debian package with files {path: bytes} and links {path: target} in its
    data.tar.xz."""
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:xz") as t:
        for path, contents in files.items():
            info = tarfile.TarInfo("./" + path)
            info.size = len(contents)
            t.addfile(info, io.BytesIO(contents))
        for path, target in links.items():
            info = tarfile.TarInfo("./" + path)
            info.type = tarfile.SYMTYPE
            info.linkname = target
            t.addfile(info)
    out = b"!<arch>\n"
    for member, body in (("debian-binary", b"2.0\n"), ("data.tar.xz", data.getvalue())):
        out += f"{member:<16}{0:<12}{0:<6}{0:<6}{100644:<8}{len(body):<10}`\n".encode() + body
        if len(body) % 2:
            out += b"\n"
    return out


class Bundle(unittest.TestCase):
    def setUp(self):
        self.ba = load(ROOT / "tools" / "bundle-appimage.py", "bundle_appimage_x11")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        lib = "usr/lib/x86_64-linux-gnu/"
        self.deb = fake_deb({lib + "libxcb-cursor.so.0.0.0": b"ELF cursor",
                             "usr/share/doc/libxcb-cursor0/copyright": b"MIT notice",
                             "usr/share/doc/libxcb-cursor0/README": b"text"},
                            {lib + "libxcb-cursor.so.0": "libxcb-cursor.so.0.0.0"})
        self.path = self.tmp / "libxcb-cursor0_0.1_amd64.deb"
        self.path.write_bytes(self.deb)
        self.ba.download = lambda url, path: self.path

    def test_libraries_under_their_soname(self):
        """The soname link is followed; only the library and the copyright notice stay."""
        self.ba.X11_DEBS = (("pool/x/libxcb-cursor0_0.1_amd64.deb",
                             hashlib.sha256(self.deb).hexdigest()),)
        out = self.tmp / "libs"
        self.ba.x11_libs(out)
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["copyright", "libxcb-cursor.so.0"])
        self.assertEqual((out / "libxcb-cursor.so.0").read_bytes(), b"ELF cursor")
        self.assertEqual((out / "copyright" / "libxcb-cursor0").read_bytes(), b"MIT notice")

    def test_a_wrong_sum_stops(self):
        """A package with another sum stops the build, and is deleted to be downloaded again."""
        self.ba.X11_DEBS = (("pool/x/libxcb-cursor0_0.1_amd64.deb", "0" * 64),)
        with self.assertRaises(OSError):
            self.ba.x11_libs(self.tmp / "libs")
        self.assertFalse(self.path.exists())

    def test_not_a_package(self):
        with self.assertRaises(OSError):
            self.ba.deb_files(b"not an archive")

    def test_the_packages_are_pinned(self):
        for path, sha256 in self.ba.X11_DEBS:
            self.assertTrue(path.startswith("pool/main/"), path)
            self.assertRegex(sha256, r"^[0-9a-f]{64}$")
        self.assertTrue(self.ba.X11_HOOK.is_file())

    def test_hook_after_the_old_sitecustomize(self):
        """The hook goes after what the Python's sitecustomize.py had, which stays."""
        self.ba.x11_libs = lambda folder: folder.mkdir(parents=True)
        site = self.tmp / "site-packages"
        site.mkdir()
        (site / "sitecustomize.py").write_text("OLD = 1\n")
        self.ba.add_x11_libs(self.tmp / "appdir", site)
        text = (site / "sitecustomize.py").read_text()
        self.assertTrue(text.startswith("OLD = 1\n"))
        self.assertIn("def _py_abbr_x11_libs(", text)
        compile(text, "sitecustomize.py", "exec")
        self.assertTrue((self.tmp / "appdir" / self.ba.X11_FOLDER).is_dir())

    def test_apprun_points_to_them(self):
        apprun = self.ba.APPRUN % {"python": "opt/python3.14/bin/python3.14",
                                   "x11": self.ba.X11_FOLDER}
        self.assertIn('export PY_ABBR_X11_LIBS="$APPDIR/opt/x11-libs"', apprun)


class Hook(unittest.TestCase):
    def setUp(self):
        self.hook = load(HOOK, "x11_hook")
        old = os.environ.pop("PY_ABBR_X11_LIBS", None)
        if old is not None:
            self.addCleanup(os.environ.__setitem__, "PY_ABBR_X11_LIBS", old)

    def test_nothing_without_the_folder(self):
        self.assertEqual(self.hook._py_abbr_x11_libs(), [])
        self.assertEqual(self.hook._py_abbr_x11_libs("/no/such/folder"), [])

    def test_the_system_ones_first(self):
        """Where the system has them, none of the copies is taken (they would fail)."""
        import ctypes.util
        names = ("xcb-cursor", "xcb-icccm", "xcb-image", "xcb-keysyms", "xcb-render-util",
                 "xcb-xkb", "xkbcommon-x11")
        if not all(ctypes.util.find_library(n) for n in names):
            self.skipTest("this system lacks some of the X11 libraries")
        with tempfile.TemporaryDirectory() as folder:
            for name in ("libxcb-cursor.so.0", "libxkbcommon.so.0", "libxkbcommon-x11.so.0"):
                Path(folder, name).touch()
            self.assertEqual(self.hook._py_abbr_x11_libs(folder), [])


if __name__ == "__main__":
    unittest.main()
