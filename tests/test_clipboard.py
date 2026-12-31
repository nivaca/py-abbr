# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Pruebas del historial del portapapeles propio: guardar, vigilar, listar y usar."""

import shutil
import struct
import tempfile
import unittest
from pathlib import Path

import support
import py_abbr_clipboard as clip
from py_abbr_config import clipboard_settings

QT = support.has_qt()
PNG = (b"\x89PNG\r\n\x1a\n" + b"\0\0\0\rIHDR" + struct.pack(">II", 40, 30) + b"\x08\x06\0\0\0"
       + b"rest of a picture")


class TempHistory(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="py-abbr-clip-"))
        self.addCleanup(shutil.rmtree, self.root)
        self.history = clip.History(self.root / "h.sqlite3", self.root / "images")


class HistoryTest(TempHistory):
    def test_text_kept_exactly_and_newest_first(self):
        self.history.add_text("  one\n")
        self.history.add_text("two")
        self.assertEqual([i["text"] for i in self.history.items()], ["two", "  one\n"])
        self.assertIsNone(self.history.add_text("   "))  # only spaces: not kept

    def test_copied_again_goes_to_the_top(self):
        first = self.history.add_text("a")
        self.history.add_text("b")
        self.assertEqual(self.history.add_text("a"), first)  # the same entry
        self.assertEqual([i["text"] for i in self.history.items()], ["a", "b"])

    def test_limits_keep_the_pinned(self):
        pinned = self.history.add_text("keep me")
        self.history.pin(pinned, True)
        for n in range(15):
            self.history.add_text(f"text {n}", max_items=10)
        items = self.history.items()
        self.assertEqual(len(items), 11)  # ten, and the pinned one
        self.assertEqual(items[0]["text"], "keep me")  # pinned first
        self.assertIsNone(self.history.add_text("x" * 100, max_bytes=50))

    def test_search_delete_clear(self):
        self.history.add_text("Café con leche")
        gone = self.history.add_text("tea")
        self.assertEqual([i["text"] for i in self.history.items("CAFE")], ["Café con leche"])
        self.history.delete(gone)
        self.assertEqual(len(self.history.items()), 1)
        kept = self.history.add_text("pinned")
        self.history.pin(kept, True)
        self.assertEqual(self.history.clear(), 1)
        self.assertEqual([i["text"] for i in self.history.items()], ["pinned"])

    def test_pictures_as_files(self):
        item_id = self.history.add_image(PNG, "image/png")
        item = self.history.get(item_id)
        self.assertEqual((item["kind"], item["width"], item["height"]), ("image", 40, 30))
        self.assertEqual(self.history.image_path(item).read_bytes(), PNG)
        self.assertEqual(clip.describe(item), "[40×30 PNG, 1 KB]")
        self.history.delete(item_id)
        self.assertFalse(self.history.image_path(item).exists())
        self.assertIsNone(self.history.add_image(b"data", "image/x-unknown"))

    def test_a_growing_selection_is_one_entry(self):
        self.history.add_text("Gal", source="primary")
        self.history.add_text("Gallia est", source="primary")
        self.history.add_text("Gallia est omnis", source="primary")
        self.assertEqual([i["text"] for i in self.history.items()], ["Gallia est omnis"])
        self.history.add_text("other", source="primary")
        self.assertEqual(len(self.history.items()), 2)


class HistoryMore(TempHistory):
    def test_old_file_gets_the_new_columns(self):
        import sqlite3
        db = sqlite3.connect(self.root / "h.sqlite3")
        db.execute("""CREATE TABLE items (
            id INTEGER PRIMARY KEY, kind TEXT NOT NULL, text TEXT, file TEXT, mime TEXT,
            digest TEXT UNIQUE NOT NULL, size INTEGER, width INTEGER, height INTEGER,
            source TEXT, created REAL, used REAL, pinned INTEGER DEFAULT 0)""")
        db.commit()
        db.close()
        item = self.history.get(self.history.add_text("x", app="kate"))
        self.assertEqual((item["app"], item["note"]), ("kate", None))

    def test_notes_filters_and_edits(self):
        a = self.history.add_text("first text", app="kate")
        b = self.history.add_text("second text")
        self.history.add_image(PNG, "image/png")
        self.history.set_note(a, "invoice for Ana")
        self.assertEqual([i["id"] for i in self.history.items("invoice")], [a])  # the note
        self.assertEqual([i["kind"] for i in self.history.items("img")], ["image"])
        self.history.pin(b, True)
        self.assertEqual([i["id"] for i in self.history.items("pin")], [b])
        self.assertEqual(len(self.history.items("today")), 3)
        self.assertEqual(len(self.history.items("hoy text")), 2)
        self.assertEqual(clip.split_filter("imágenes gato"), ("image", "gato"))
        self.assertEqual(clip.split_filter("pinza"), ("", "pinza"))
        # the text changed to the one of another entry: they become one
        self.history.set_text(a, "second text")
        items = [i for i in self.history.items() if i["kind"] == "text"]
        self.assertEqual(len(items), 1)
        self.assertEqual((items[0]["id"], items[0]["note"], items[0]["pinned"]),
                         (a, "invoice for Ana", 1))

    @unittest.skipUnless(QT, "no Qt binding")
    def test_entry_changes(self):
        from py_abbr_entry import changes
        item = {"kind": "text", "text": "a", "note": None}
        self.assertEqual(changes(item, "a", ""), {})
        self.assertEqual(changes(item, "b", " tag "), {"text": "b", "note": "tag"})
        self.assertEqual(changes(item, "  ", ""), {})  # not an empty text
        self.assertEqual(changes({"kind": "image", "note": "x"}, "", ""), {"note": ""})


class Settings(unittest.TestCase):
    def test_checked(self):
        s = clipboard_settings({"history": "nonsense", "max_items": 1, "exclude": ["KeePassXC "],
                                "images": "yes"})
        self.assertEqual((s["history"], s["max_items"], s["exclude"], s["images"]),
                         ("own", 10, ["keepassxc"], True))

    def test_patterns_keep_their_case_and_bad_ones_go(self):
        s = clipboard_settings({"ignore": [r"^\d{6}$", "(unclosed", "PIN \\w+", " "],
                                "max_age_days": -3, "max_images_mb": -5})
        self.assertEqual(s["ignore"], [r"^\d{6}$", "PIN \\w+"])
        self.assertEqual((s["max_age_days"], s["max_images_mb"]), (0, 0))
        self.assertEqual(clipboard_settings({})["max_images_mb"], 100)


class ReadWayland(unittest.TestCase):
    def test_reading_stops_at_the_limit(self):
        # a clipboard without end (or of GB): read only up to the limit, then stopped
        import time

        start = time.monotonic()
        self.assertIsNone(clip.run_quiet(["cat", "/dev/zero"], limit=100_000, timeout=20))
        self.assertLess(time.monotonic() - start, 5)
        self.assertEqual(clip.run_quiet(["printf", "abc"], limit=3), b"abc")
        self.assertIsNone(clip.run_quiet(["printf", "abcd"], limit=3))
        self.assertIsNone(clip.run_quiet(["false"]))

    def test_items_of_a_long_history(self):
        # the window asks for so many: found with the database's order, not all read
        root = Path(tempfile.mkdtemp(prefix="py-abbr-items-"))
        self.addCleanup(shutil.rmtree, root)
        history = clip.History(root / "h.sqlite3", root / "images")
        for i in range(30):
            history.add_text(f"entry {i}", max_items=100)
        self.assertEqual([r["text"] for r in history.items("entry 2", 2)],
                         ["entry 29", "entry 28"])
        self.assertEqual(len(history.items(limit=5)), 5)
        self.assertEqual(len(history.items()), 30)

    def fake(self, outputs):
        calls = []

        def run(cmd, limit=None, timeout=3):
            calls.append(cmd)
            for key, value in outputs.items():
                if key in cmd:
                    return value
            return outputs.get("--list-types")
        return run, calls

    def test_text(self):
        run, calls = self.fake({"--list-types": b"text/plain\ntext/plain;charset=utf-8\n",
                                "--no-newline": "hola".encode()})
        event = clip.read_wayland("clipboard", "data", 1000, True, run=run)
        self.assertEqual(event["text"], "hola")
        self.assertIn("text/plain;charset=utf-8", calls[1])

    def test_a_password_copied_while_reading(self):
        # the types, then the text: a password manager can copy in between, and its
        # text was kept without the mark (the types are asked again after reading)
        answers = iter([b"text/plain\n", b"text/plain\n" + clip.SECRET_TYPE.encode() + b"\n"])

        def run(cmd, limit=None, timeout=3):
            if "--list-types" in cmd:
                return next(answers)
            return b"secret" if clip.SECRET_TYPE in cmd else b"hunter2"

        event = clip.read_wayland("clipboard", "data", 1000, True, run=run)
        self.assertNotIn("text", event)

    def test_password_is_secret(self):
        run, _ = self.fake({"--list-types": f"text/plain\n{clip.SECRET_TYPE}\n".encode(),
                            clip.SECRET_TYPE: b"secret"})
        event = clip.read_wayland("clipboard", "data", 1000, True, run=run)
        self.assertTrue(event["secret"])
        self.assertNotIn("text", event)

    def test_picture_and_empty(self):
        run, _ = self.fake({"--list-types": b"image/png\n", "image/png": PNG})
        self.assertEqual(clip.read_wayland("primary", "data", 10_000, True, run=run)["image"], PNG)
        self.assertNotIn("image", clip.read_wayland("clipboard", "data", 10_000, False, run=run))
        self.assertEqual(clip.read_wayland("clipboard", "nil", 1, True, run=run)["state"], "nil")


class WatcherTest(TempHistory):
    def watcher(self, **settings):
        values = clipboard_settings(settings)
        self.restored = []
        return clip.Watcher(self.history, lambda: values, set_entry=self.restored.append,
                            backend="wayland")

    def test_keeps_text_not_secrets(self):
        w = self.watcher()
        w.handle({"source": "clipboard", "state": "data", "types": ["text/plain"], "text": "x"})
        w.handle({"source": "clipboard", "state": "data", "types": ["t"], "secret": True})
        self.assertEqual([i["text"] for i in self.history.items()], ["x"])

    def test_tells_where_a_password_is(self):
        w = self.watcher()
        heard = []
        w.on_secret = heard.append
        secret = {"state": "data", "types": ["t"], "secret": True}
        w.handle({"source": "clipboard", **secret})
        w.handle({"source": "clipboard", **secret})  # the same: not told again
        w.pause()  # paused, it still tells what is copied
        w.handle({"source": "primary", **secret})
        w.handle({"source": "clipboard", "state": "data", "types": ["t"], "text": "x"})
        w.handle({"source": "primary", "state": "nil"})  # emptied: no password there
        self.assertEqual(heard, [{"clipboard"}, {"clipboard", "primary"}, {"primary"}, set()])

    def test_where_it_was_copied(self):
        w = self.watcher()
        w.active_window = lambda callback: callback(["kate", "org.kde.kate"])
        w.handle({"source": "clipboard", "state": "data", "types": ["t"], "text": "x"})
        self.assertEqual(self.history.items()[0]["app"], "kate")
        asked = []
        w.active_window = lambda callback: asked.append(1)
        w.handle({"source": "primary", "state": "data", "types": ["t"], "text": "sel"})
        self.assertEqual(asked, [])  # not for each selection

    def test_selection_in_step(self):
        from gi.repository import GLib
        sent = []
        w = self.watcher(sync_selection=True)
        w.set_text = lambda text, target: sent.append((text, target))
        for text in ("a", "ab", "abc"):  # a selection that grows: only the last goes
            w.handle({"source": "primary", "state": "data", "types": ["t"], "text": text})
        loop = GLib.MainLoop()
        GLib.timeout_add(clip.SYNC_DELAY_MS + 200, loop.quit)
        loop.run()
        self.assertEqual(sent, [("abc", "clipboard")])
        # it comes back from the clipboard: not sent again
        w.handle({"source": "clipboard", "state": "data", "types": ["t"], "text": "abc"})
        self.assertIsNone(w.sync_timer)
        # the selection is not kept unless primary is on
        self.assertEqual([i["text"] for i in self.history.items()], ["abc"])
        self.assertEqual(self.history.items()[0]["source"], "clipboard")

    def test_ignored_texts(self):
        w = self.watcher(ignore=[r"^\d{6}$", "(?i)iban"])
        for text in ("123456", "my IBAN is …", "1234567"):
            w.handle({"source": "clipboard", "state": "data", "types": ["t"], "text": text})
        self.assertEqual([i["text"] for i in self.history.items()], ["1234567"])

    def test_what_py_abbr_pastes_is_not_kept(self):
        note = self.root / "pasting.json"
        original = clip.PASTING_FILE
        clip.PASTING_FILE = note
        try:
            clip.mark_pasting("\\emph{}", None)
            w = self.watcher()
            w.handle({"source": "clipboard", "state": "data", "types": ["t"], "text": "\\emph{}"})
            w.handle({"source": "clipboard", "state": "data", "types": ["t"], "text": "other"})
            self.assertEqual([i["text"] for i in self.history.items()], ["other"])
            note.write_text('{"until": 0, "digests": []}')  # a note that ended
            self.assertFalse(clip.being_pasted("\\emph{}"))
        finally:
            clip.PASTING_FILE = original

    def test_paused(self):
        w = self.watcher()
        w.pause(5)
        self.assertTrue(w.paused())
        w.handle({"source": "clipboard", "state": "data", "types": ["t"], "text": "secret"})
        w.handle({"source": "clipboard", "state": "nil"})  # not even put back
        w.resume()
        w.handle({"source": "clipboard", "state": "data", "types": ["t"], "text": "kept"})
        self.assertEqual([i["text"] for i in self.history.items()], ["kept"])
        self.assertEqual(self.restored, [])
        w.pause()  # until resumed
        self.assertEqual(w.paused_until, float("inf"))

    def test_old_entries_forgotten(self):
        import time
        old = self.history.add_text("old")
        pinned = self.history.add_text("old but pinned")
        self.history.pin(pinned, True)
        with self.history._db() as db:  # ten days ago
            db.execute("UPDATE items SET used=?", (time.time() - 10 * clip.DAY,))
        self.history.add_text("new")
        self.assertEqual(self.history.forget_older(0), 0)  # 0: never
        self.assertEqual(self.history.forget_older(30), 0)
        self.assertEqual(self.history.forget_older(7), 1)
        self.assertIsNone(self.history.get(old))
        self.assertEqual(sorted(i["text"] for i in self.history.items()),
                         ["new", "old but pinned"])

    def test_orphan_pictures_swept(self):
        kept = self.history.add_image(PNG, "image/png")
        (self.history.images / "left.png").write_bytes(PNG)  # no entry uses it
        self.assertEqual(self.history.sweep_images(min_age=3600), 0)  # too new to tell
        self.assertEqual(self.history.sweep_images(min_age=-1), 1)
        self.assertEqual([p.name for p in self.history.images.iterdir()],
                         [self.history.get(kept)["file"]])

    def test_pictures_take_at_most_max_images_mb(self):
        """Past the limit the oldest pictures go; the pinned one and the last one stay,
        and so do the texts."""
        big = [PNG + bytes([n]) * 600_000 for n in range(3)]  # 0.6 MB each
        first = self.history.add_image(big[0], "image/png")
        self.history.pin(first, True)
        second = self.history.add_image(big[1], "image/png")
        self.history.add_text("a text")
        last = self.history.add_image(big[2], "image/png")
        self.assertEqual(self.history.limit_images(0), 0)  # 0: no limit
        self.assertEqual(self.history.limit_images(1, keep=last), 1)
        self.assertIsNone(self.history.get(second))
        self.assertEqual(sorted(i["id"] for i in self.history.items() if i["kind"] == "image"),
                         sorted([first, last]))
        self.assertIn("a text", [i["text"] for i in self.history.items()])
        self.assertEqual(len(list(self.history.images.iterdir())), 2)  # its file went too

    def test_the_watcher_keeps_the_pictures_in_their_limit(self):
        w = self.watcher(max_images_mb=1)
        for n in range(3):
            w.keep({"source": "clipboard", "image": PNG + bytes([n]) * 600_000,
                    "mime": "image/png"})
        sizes = [i["size"] for i in self.history.items() if i["kind"] == "image"]
        self.assertEqual(len(sizes), 1)  # 1.2 MB is too much: only the last one
        self.assertEqual(self.history.items()[0]["kind"], "image")

    def test_connections_are_closed(self):
        import gc
        import warnings

        with warnings.catch_warnings():
            warnings.simplefilter("error", ResourceWarning)
            self.history.add_text("x")
            self.history.items()
            gc.collect()  # an unclosed connection would warn here

    def test_excluded_programs(self):
        w = self.watcher(exclude=["org.keepassxc.keepassxc"])
        w.active_window = lambda callback: callback(["org.keepassxc.keepassxc"])
        w.handle({"source": "clipboard", "state": "data", "types": ["t"], "text": "pw"})
        w.active_window = lambda callback: callback(["org.kde.kate"])
        w.handle({"source": "clipboard", "state": "data", "types": ["t"], "text": "ok"})
        self.assertEqual([i["text"] for i in self.history.items()], ["ok"])

    def test_puts_the_last_back_when_empty(self):
        from gi.repository import GLib

        self.history.add_text("last one")
        w = self.watcher()
        original = clip.run_quiet
        clip.run_quiet = lambda cmd, limit=None, timeout=3: None  # still empty
        try:
            w.handle({"source": "clipboard", "state": "nil", "types": []})
            loop = GLib.MainLoop()
            GLib.timeout_add(clip.RESTORE_DELAY_MS + 200, loop.quit)
            loop.run()
        finally:
            clip.run_quiet = original
        self.assertEqual([i["text"] for i in self.restored], ["last one"])

    def test_not_put_back_when_turned_off_or_filled(self):
        self.history.add_text("last one")
        w = self.watcher(keep_contents=False)
        w.handle({"source": "clipboard", "state": "nil", "types": []})
        original = clip.run_quiet
        clip.run_quiet = lambda cmd, limit=None, timeout=3: b"text/plain\n"  # Klipper did it
        try:
            self.assertFalse(self.watcher().restore_if_empty())
        finally:
            clip.run_quiet = original
        self.assertEqual(self.restored, [])

    def test_not_put_back_over_a_newer_copy(self):
        """On X11 nothing says whether it is still empty: a copy made meanwhile wins."""
        self.history.add_text("last one")
        w = self.watcher()
        w.backend = "xcb"
        w.handle({"source": "clipboard", "state": "nil", "types": []})
        emptied = w.changes
        w.handle({"source": "clipboard", "state": "data", "types": ["t"], "text": "new"})
        self.assertFalse(w.restore_if_empty(emptied))
        self.assertEqual(self.restored, [])
        w.restore_if_empty(w.changes)  # nothing since: put back
        self.assertEqual([i["text"] for i in self.restored], ["new"])


class EngineTest(TempHistory):
    def setUp(self):
        super().setUp()
        self.desk = support.desktop("x")
        from py_abbr_config import Usage
        from py_abbr_engine import Engine
        import py_abbr_engine

        self.images = []
        py_abbr_engine.set_clipboard_image = lambda path, mime: self.images.append((str(path), mime))
        self.engine = Engine(support.config(), Usage(), "a", "/a")
        self.engine.history = self.history

    def test_clip_lists_and_copies_the_own_history(self):
        self.history.add_text("first")
        image = self.history.add_image(PNG, "image/png")
        results = self.engine.match("ex clip")
        self.assertEqual(results[0].icon, "image-x-generic")  # the newest
        self.assertEqual(results[1].title, "first")
        self.engine.run(results[1].id)
        self.assertEqual(self.desk.copied[-1][0], "first")
        self.engine.run(results[0].id)
        self.assertEqual(self.images[-1][1], "image/png")
        self.assertTrue(self.engine.pin(results[1].id))
        self.assertTrue(self.history.items()[0]["pinned"])
        self.assertTrue(self.engine.forget(f"\x1bh{image}"))
        self.assertEqual(len(self.history.items()), 1)

    def test_klipper_when_asked(self):
        self.desk.history = ["from klipper"]
        self.engine.cfg.clipboard = dict(self.engine.cfg.clipboard, history="klipper")
        titles = [r.title for r in self.engine.match("ex clip")]
        self.assertIn("from klipper", titles)


@unittest.skipUnless(QT, "no Qt binding")
class HelperTest(unittest.TestCase):
    def test_events_of_the_x11_helper(self):
        from py_abbr_qt.QtCore import QMimeData
        from py_abbr_qt.QtWidgets import QApplication
        import py_abbr_clipwatch as helper

        QApplication.instance() or QApplication([])
        mime = QMimeData()
        mime.setText("hello")
        event = helper.event_of(mime, "clipboard")
        self.assertEqual((event["state"], event["text"]), ("data", "hello"))
        # a text over the limit is not sent: the history would not keep it
        self.assertNotIn("text", helper.event_of(mime, "clipboard", 3))
        self.assertEqual(helper.event_of(mime, "clipboard", 5)["text"], "hello")
        mime.setData(clip.SECRET_TYPE, b"secret")
        self.assertTrue(helper.event_of(mime, "clipboard")["secret"])
        self.assertEqual(helper.event_of(QMimeData(), "primary")["state"], "nil")
        picture = QMimeData()
        picture.setData("image/png", PNG)
        self.assertIn("image", helper.event_of(picture, "clipboard", len(PNG)))
        self.assertNotIn("image", helper.event_of(picture, "clipboard", len(PNG) - 1))


if __name__ == "__main__":
    unittest.main()
