"""Lo que el programa guarda es solo del usuario: carpetas 0700 y archivos 0600."""

import os
import sqlite3
import stat
import tempfile
import unittest
from pathlib import Path

import support  # noqa: F401  (las carpetas XDG de prueba, antes que nada)

import py_abbr_clipboard as clip
import py_abbr_config as config
import py_abbr_settings_io as sio


def mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


class Private(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(dir=support.WORK))
        old = os.umask(0o022)  # el de siempre: sin cuidado, saldría 0644
        self.addCleanup(os.umask, old)

    def test_atomic_write_is_private(self):
        path = self.dir / "state" / "usage.json"
        config.atomic_write(path, "{}")
        self.assertEqual(mode(path), 0o600)
        # an old file of 0644 becomes private when it is written again
        path.chmod(0o644)
        config.atomic_write(path, "{}")
        self.assertEqual(mode(path), 0o600)

    def test_private_dir(self):
        folder = self.dir / "a" / "b"
        config.private_dir(folder)
        self.assertEqual(mode(folder), 0o700)
        folder.chmod(0o755)
        config.private_dir(folder)
        self.assertEqual(mode(folder), 0o700)

    def test_history_is_private(self):
        history = clip.History(self.dir / "state" / "clipboard.sqlite3",
                               self.dir / "state" / "images")
        history.add_text("a secret copy")
        from test_images import png

        history.add_image(png(4, 3), "image/png")
        self.assertEqual(mode(history.path.parent), 0o700)
        self.assertEqual(mode(history.images), 0o700)
        for path in history.path.parent.glob("clipboard.sqlite3*"):
            self.assertEqual(mode(path), 0o600, path.name)
        with sqlite3.connect(history.path) as db:
            pass
        with history._db() as db:  # what is deleted is overwritten too
            self.assertEqual(db.execute("PRAGMA secure_delete").fetchone()[0], 1)

    def test_an_old_history_becomes_private(self):
        folder = self.dir / "old"
        folder.mkdir(mode=0o755)
        path = folder / "clipboard.sqlite3"
        sqlite3.connect(path).close()
        path.chmod(0o644)
        history = clip.History(path, folder / "images")
        history.add_text("x")
        self.assertEqual(mode(folder), 0o700)
        self.assertEqual(mode(path), 0o600)

    def test_backups_are_private(self):
        source = self.dir / "abbreviations.toml"
        source.write_text("[abbr.x]\ntext = 'y'\n")
        copy = sio.back_up(source, self.dir / "backups")
        self.assertEqual(mode(copy.parent), 0o700)
        self.assertEqual(mode(copy), 0o600)


if __name__ == "__main__":
    unittest.main()
