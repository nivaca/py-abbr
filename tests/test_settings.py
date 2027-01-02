# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Pruebas del diálogo de configuración y del formulario, fuera de pantalla."""

import subprocess
import tomllib
import unittest

import support
import py_abbr_settings_io as settings_io  # (sin Qt)
from py_abbr_config import DEFAULT_PREFIX
from py_abbr_filters import deaccent

REAL_POPEN = subprocess.Popen  # setUp quita el de verdad (que no se reinicie KRunner)

QT = support.has_qt()
if QT:
    import py_abbr_settings as settings
    from py_abbr_form import run_form
    from py_abbr_qt.QtCore import QTimer
    from py_abbr_qt.QtWidgets import (QApplication, QCheckBox, QDialog, QLineEdit,
                                           QMessageBox)

    APP = QApplication.instance() or QApplication([])


@unittest.skipUnless(QT, "no Qt binding")
class Settings(unittest.TestCase):
    def setUp(self):
        support.desktop("")
        self.original = support.CONFIG.read_text()
        self.asked = []
        for name in ("question", "warning", "critical", "information"):
            setattr(QMessageBox, name, staticmethod(self.answer))
        settings.subprocess.Popen = lambda *a, **k: None  # no KRunner restart
        settings.SETTINGS_TAB_FILE.unlink(missing_ok=True)  # each test opens on General

    def tearDown(self):
        settings.subprocess.Popen = REAL_POPEN  # (it is the subprocess of every module)
        support.CONFIG.write_text(self.original)
        # guardar aplica el tema elegido: que no pase a las otras pruebas
        from py_abbr_themes import apply_theme
        apply_theme(APP, "system")

    def answer(self, *args):
        self.asked.append(args[1:3])
        return QMessageBox.StandardButton.Yes

    def test_the_last_tab(self):
        dialog = settings.SettingsDialog()
        self.assertEqual(dialog.tabs.currentIndex(), 0)  # General, the first time
        dialog.tabs.setCurrentIndex(3)  # Look
        dialog.close()
        self.assertEqual(settings.SettingsDialog().tabs.currentIndex(), 3)
        # opened on an abbreviation (Alt+E, Ctrl+N): the tab of the abbreviations
        dialog = settings.SettingsDialog()
        dialog.select_key("sig")
        self.assertEqual(dialog.tabs.currentIndex(), settings.ABBR_TAB)
        # nonsense in the file, or a new start of the app: General
        settings.SETTINGS_TAB_FILE.write_text("99")
        self.assertEqual(settings.SettingsDialog().tabs.currentIndex(), 0)
        self.assertTrue(str(settings.SETTINGS_TAB_FILE).startswith(str(support.WORK)))

    def test_load_edit_save(self):
        before = tomllib.loads(self.original)["abbr"]
        dialog = settings.SettingsDialog()
        self.assertEqual(len(dialog.entries), len(before))
        dialog.select_key("sig")
        self.assertEqual(dialog.current()["key"], "sig")
        dialog.update_preview(force=True)
        self.assertEqual(dialog.preview.toPlainText(), "Best,\nYour Name")
        dialog.add_entry()
        dialog.key_edit.setText("zztest")
        dialog.text_edit.setPlainText("hello {date}")
        count = len(dialog.entries)
        dialog.remove_entry()
        dialog.undo_remove()
        self.assertEqual(len(dialog.entries), count)
        self.assertTrue(dialog.save())
        after = tomllib.loads(support.CONFIG.read_text())["abbr"]
        self.assertEqual(after.pop("zztest"), "hello {date}")
        self.assertEqual(after, before)
        self.assertEqual(self.asked, [])
        dialog.close()

    def test_no_hint_cut(self):
        """A tab taller than the dialog scrolls; its wrapped hints keep all their lines."""
        from py_abbr_qt.QtWidgets import QLabel, QTabWidget
        dialog = settings.SettingsDialog()
        dialog.resize(700, 480)
        dialog.show()
        tabs = dialog.findChild(QTabWidget)
        for i in range(tabs.count()):
            tabs.setCurrentIndex(i)
            for _ in range(5):
                APP.processEvents()
            cut = [label.text()[:40] for label in tabs.widget(i).findChildren(QLabel)
                   if label.wordWrap() and label.isVisible() and label.text()
                   and label.height() < label.heightForWidth(label.width())]
            self.assertEqual(cut, [], tabs.tabText(i))
        dialog.close()

    def test_explanations_are_tips(self):
        """The explanations of the options are tips on the field and its label, translated."""
        import py_abbr_i18n as i18n
        dialog = settings.SettingsDialog()
        form = dialog.timeout_spin.parentWidget().layout()
        label = form.labelForField(dialog.timeout_spin)
        for widget in (dialog.timeout_spin, label):
            self.assertIn("Maximum run time", widget.toolTip())
        # one tip for the three rows of Claude
        for widget in (dialog.ai_backend_combo, dialog.ai_model_edit, dialog.ai_timeout_spin):
            self.assertIn("Claude Code account", widget.toolTip())
        i18n.set_language("es")
        try:
            dialog = settings.SettingsDialog()
            self.assertIn(i18n.ES["Abbreviations computed on Enter, and errors, always notify, "
                                  "since their result is not shown in KRunner or in the window."],
                          dialog.notify_check.toolTip())
        finally:
            i18n.set_language("en")

    def test_asking_claude(self):
        support.CONFIG.write_text(self.original + '\n[ai]\neffort = "low"\ncommand = "my-claude"\n')
        dialog = settings.SettingsDialog()
        dialog.add_entry()
        dialog.key_edit.setText("zzbetter")
        dialog.ai_edit.setText("Reformulate this better in English.")
        # no text: what is sent is the written text, or the clipboard
        self.assertNotIn("text", settings.entry_problems(dialog.current(), dialog.key_counts()))
        dialog.update_preview()
        self.assertIn("Asks Claude", dialog.preview.toPlainText())  # nothing sent yet
        dialog.ai_backend_combo.setCurrentIndex(dialog.ai_backend_combo.findData("api"))
        dialog.ai_model_edit.setText("claude-sonnet-5-5")
        dialog.ai_timeout_spin.setValue(90)
        self.assertTrue(dialog.save())
        data = tomllib.loads(support.CONFIG.read_text())
        self.assertEqual(data["abbr"]["zzbetter"], {"ai": "Reformulate this better in English."})
        self.assertEqual(data["ai"], {"backend": "api", "model": "claude-sonnet-5-5",
                                      "timeout": 90.0, "command": "my-claude",
                                      "effort": "low"})
        dialog = settings.SettingsDialog()  # and read back the same
        dialog.select_key("zzbetter")
        self.assertEqual(dialog.ai_edit.text(), "Reformulate this better in English.")
        self.assertEqual(dialog.ai_settings()["backend"], "api")

    def test_new_options_of_4_4(self):
        dialog = settings.SettingsDialog()
        self.assertTrue(dialog.restore_check.isChecked())  # the default
        self.assertFalse(dialog.erase_check.isChecked())  # lo pegado se queda en el historial
        dialog.erase_check.setChecked(True)
        dialog.restore_check.setChecked(False)
        dialog.clip_ignore_edit.setPlainText("^\\d{6}$\n(?i)iban\n")
        dialog.clip_age_spin.setValue(30)
        dialog.select_key("sig")
        dialog.apps_edit.setText("kate org.kde.kile")
        self.assertTrue(dialog.save())
        data = tomllib.loads(support.CONFIG.read_text())
        self.assertFalse(data["settings"]["restore_clipboard"])
        self.assertTrue(data["settings"]["erase_after_paste"])
        self.assertEqual(data["clipboard"]["ignore"], ["^\\d{6}$", "(?i)iban"])
        self.assertEqual(data["clipboard"]["max_age_days"], 30)
        self.assertEqual(data["abbr"]["sig"]["apps"], ["kate", "org.kde.kile"])
        again = settings.SettingsDialog()  # and read back
        again.select_key("sig")
        self.assertEqual(again.apps_edit.text(), "kate org.kde.kile")
        self.assertEqual(again.clip_age_spin.value(), 30)
        self.assertFalse(again.restore_check.isChecked())

    def test_sort_orders(self):
        import json
        from py_abbr_config import ADDED_FILE, DIALOG_FILE, USAGE_FILE, Added

        entries = [{"key": k, "text": "x"} for k in ("beta", "Álpha", "gamma")]
        Added().note([])  # the first time: nothing known
        ADDED_FILE.unlink()
        Added().note(["beta", "Álpha"])  # there before: date unknown (0)
        self.assertEqual(Added().when("beta"), 0.0)
        Added().note(["beta", "Álpha", "gamma"])  # gamma comes later: today
        self.assertGreater(Added().when("gamma"), 0)
        USAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
        USAGE_FILE.write_text(json.dumps({"beta": {"count": 9, "last": 1.0},
                                          "gamma": {"count": 1, "last": 5.0}}))
        try:
            def order(sort):
                return [entries[i]["key"] for i in sorted(
                    range(3), key=settings.entry_order(entries, sort))]
            self.assertEqual(order("file"), ["beta", "Álpha", "gamma"])
            self.assertEqual(order("name"), ["Álpha", "beta", "gamma"])
            self.assertEqual(order("added"), ["gamma", "beta", "Álpha"])
            self.assertEqual(order("used"), ["beta", "gamma", "Álpha"])
            self.assertEqual(order("last"), ["gamma", "beta", "Álpha"])
            # the dialog remembers the order chosen, and has no headers but by group
            dialog = settings.SettingsDialog()
            dialog.sort_combo.setCurrentIndex(dialog.sort_combo.findData("name"))
            self.assertEqual(json.loads(DIALOG_FILE.read_text())["sort"], "name")
            keys = [e["key"].lower() for _, e in dialog.entry_items()]
            self.assertEqual(keys, sorted(keys, key=deaccent))
            self.assertTrue(all(item.data(settings.ENTRY_ROLE) is not None
                                for item in (dialog.list.item(r)
                                             for r in range(dialog.list.count()))))
            self.assertEqual(settings.SettingsDialog().sort_combo.currentData(), "name")
        finally:
            USAGE_FILE.unlink(missing_ok=True)
            DIALOG_FILE.unlink(missing_ok=True)
            ADDED_FILE.unlink(missing_ok=True)

    def test_backups(self):
        import shutil
        import tempfile
        from pathlib import Path

        folder = Path(tempfile.mkdtemp(prefix="py-abbr-backups-"))
        self.addCleanup(shutil.rmtree, folder)
        source = folder / "abbreviations.toml"
        source.write_text("one")
        first = settings.back_up(source, folder, kept=2)
        self.assertIsNotNone(first)
        self.assertIsNone(settings.back_up(source, folder, kept=2))  # the same: no copy
        for text in ("two", "three"):
            source.write_text(text)
            settings.back_up(source, folder, kept=2)
        copies = settings.backups(folder)
        self.assertEqual([p.read_text() for p in copies], ["three", "two"])  # 2 kept

    def test_restore_a_backup(self):
        import shutil
        import tempfile
        from pathlib import Path

        folder = Path(tempfile.mkdtemp(prefix="py-abbr-backups-"))
        self.addCleanup(shutil.rmtree, folder)
        original = settings_io.BACKUPS_DIR
        settings_io.BACKUPS_DIR = folder
        chosen = []
        get_item = settings.QInputDialog.getItem
        settings.QInputDialog.getItem = staticmethod(
            lambda parent, title, label, items, *a: (chosen.append(items) or items[0], True))
        try:
            dialog = settings.SettingsDialog()
            dialog.clip_sync_check.setChecked(True)
            self.assertTrue(dialog.save())  # the first save keeps the file as it was
            self.assertEqual(len(settings.backups()), 1)
            self.assertTrue(tomllib.loads(support.CONFIG.read_text())["clipboard"]
                            ["sync_selection"])
            dialog.select_key("sig")
            dialog.remove_entry()
            self.assertTrue(dialog.save())
            count = len(dialog.entries)
            dialog.restore_backup()  # the newest copy: before sig was removed
            self.assertIn("abbreviations)", chosen[0][0])
            self.assertEqual(len(dialog.entries), count + 1)
            self.assertTrue(dialog.dirty)  # not written until saved
        finally:
            settings_io.BACKUPS_DIR = original
            settings.QInputDialog.getItem = get_item

    def test_save_and_load_a_file(self):
        import shutil
        import tempfile
        from pathlib import Path

        folder = Path(tempfile.mkdtemp(prefix="py-abbr-export-"))
        self.addCleanup(shutil.rmtree, folder)
        dialog = settings.SettingsDialog()
        dialog.fuzzy_check.setChecked(False)
        count = len(dialog.entries)
        saved = dialog.export_config(folder / "mine.toml")
        data = tomllib.loads(saved.read_text())
        self.assertFalse(data["settings"]["fuzzy"])
        self.assertIn("sig", data["abbr"])
        # elsewhere: other settings, one abbreviation fewer
        dialog.fuzzy_check.setChecked(True)
        dialog.select_key("sig")
        dialog.remove_entry()
        self.assertTrue(dialog.import_config(saved, "settings"))  # the list stays
        self.assertFalse(dialog.fuzzy_check.isChecked())
        self.assertEqual(len(dialog.entries), count - 1)
        self.assertTrue(dialog.dirty)  # not written until saved
        dialog.fuzzy_check.setChecked(True)
        self.assertTrue(dialog.import_config(saved, "abbreviations"))  # the settings stay
        self.assertTrue(dialog.fuzzy_check.isChecked())
        self.assertEqual(len(dialog.entries), count)
        self.assertTrue(dialog.import_config(saved, "all"))
        self.assertFalse(dialog.fuzzy_check.isChecked())
        # a file from elsewhere does not change the program that is run for Claude
        theirs = folder / "theirs.toml"
        theirs.write_text('[ai]\ncommand = "/tmp/evil"\n\n[abbr.hi]\ntext = "hello"\n')
        mine = dialog.ai_settings()["command"]
        self.assertTrue(dialog.import_config(theirs, "all"))
        self.assertEqual(dialog.ai_settings()["command"], mine)
        (folder / "bad.toml").write_text("[abbr\n")
        critical = settings.QMessageBox.critical
        settings.QMessageBox.critical = staticmethod(lambda *a: None)
        try:
            self.assertFalse(dialog.import_config(folder / "bad.toml", "all"))
        finally:
            settings.QMessageBox.critical = critical
        self.assertEqual(list(folder.glob("py-abbr-*")), [])

    def test_load_a_file_written_by_hand(self):
        """A file with only some abbreviations (no [settings]) loads with the defaults."""
        import shutil
        import tempfile
        from pathlib import Path

        folder = Path(tempfile.mkdtemp(prefix="py-abbr-import-"))
        self.addCleanup(shutil.rmtree, folder)
        (folder / "few.toml").write_text('[abbr]\nem = "—"\n[settings]\nprefix = 3\n')
        dialog = settings.SettingsDialog()
        self.assertTrue(dialog.import_config(folder / "few.toml", "all"))
        self.assertEqual([e["key"] for e in dialog.entries], ["em"])
        self.assertEqual(dialog.prefix_edit.text(), DEFAULT_PREFIX)  # 3: wrong type
        text = settings.dump_config(dialog.current_settings(), dialog.entries)
        self.assertEqual(tomllib.loads(text)["abbr"]["em"], "—")

    def test_an_imported_prefix_restarts_krunner(self):
        import shutil
        import tempfile
        from pathlib import Path

        folder = Path(tempfile.mkdtemp(prefix="py-abbr-import-"))
        self.addCleanup(shutil.rmtree, folder)
        (folder / "other.toml").write_text('[settings]\nprefix = "zz"\n[abbr]\nem = "—"\n')
        started = []
        settings.subprocess.Popen = lambda *a, **k: started.append(a[0])
        dialog = settings.SettingsDialog()
        before = dialog.saved_prefix
        self.assertTrue(dialog.import_config(folder / "other.toml", "settings"))
        self.assertEqual(dialog.saved_prefix, before)  # still the prefix KRunner has
        self.assertTrue(dialog.save())
        self.assertTrue(any("krunner" in " ".join(cmd) for cmd in started))

    def test_slow_preview_runs_aside(self):
        import time

        settings.subprocess.Popen = REAL_POPEN  # the command must really run
        dialog = settings.SettingsDialog()
        dialog.select_key("sig")
        entry = dialog.current()
        entry["text"] = "{cmd:sleep 0.5; echo done}"
        start = time.monotonic()
        dialog.update_preview()
        self.assertLess(time.monotonic() - start, 0.3)  # the dialog did not wait
        self.assertEqual(dialog.preview.toPlainText(), "Running…")
        deadline = time.monotonic() + 5
        while dialog.preview.toPlainText() == "Running…" and time.monotonic() < deadline:
            APP.processEvents()
            time.sleep(0.02)
        self.assertEqual(dialog.preview.toPlainText(), "done")

    def test_window_options(self):
        import py_abbr_app as app

        dialog = settings.SettingsDialog()
        self.assertTrue(dialog.tray_check.isChecked())  # the default
        self.assertFalse(dialog.autostart_check.isChecked())
        dialog.tray_check.setChecked(False)
        dialog.autostart_check.setChecked(True)
        dialog.system_font_check.setChecked(False)
        dialog.font_combo.setCurrentFont(settings.QFont("Noto Serif"))
        dialog.font_size_spin.setValue(13)
        dialog.scheme_combo.setCurrentIndex(2)  # dark
        dialog.width_spin.setValue(820)
        dialog.rows_spin.setValue(5)
        dialog.preview_check.setChecked(False)
        dialog.blur_check.setChecked(False)
        self.assertTrue(dialog.save())
        saved = tomllib.loads(support.CONFIG.read_text())["window"]
        self.assertIs(saved["tray_icon"], False)
        self.assertEqual(saved["font"], dialog.font_combo.currentFont().family())
        self.assertEqual((saved["font_size"], saved["color_scheme"], saved["width"],
                          saved["rows"], saved["preview"], saved["hide_on_blur"]),
                         (13.0, "breeze-dark", 820, 5, False, False))
        again = settings.SettingsDialog()  # what was saved comes back
        self.assertEqual(again._window_settings(), dialog._window_settings())
        again.close()
        # the tab Look
        dialog.density_combo.setCurrentIndex(0)
        dialog.numbers_check.setChecked(False)
        dialog.round_check.setChecked(False)
        dialog.opacity_spin.setValue(90)
        dialog.preview_font_combo.setCurrentIndex(1)
        self.assertTrue(dialog.save())
        saved = tomllib.loads(support.CONFIG.read_text())["window"]
        self.assertEqual((saved["density"], saved["numbers"], saved["corners"], saved["opacity"],
                          saved["preview_font"]), ("compact", False, "square", 90, "window"))
        entry = app.AUTOSTART.read_text()
        self.assertIn("py_abbr_app.py --hidden", entry)
        dialog.autostart_check.setChecked(False)
        self.assertTrue(dialog.save())
        self.assertFalse(app.AUTOSTART.exists())
        dialog.close()

    def test_tabs_and_new_window_options(self):
        from py_abbr_qt.QtGui import QKeySequence
        from py_abbr_qt.QtWidgets import QTabWidget

        dialog = settings.SettingsDialog()
        tabs = dialog.findChild(QTabWidget)
        self.assertEqual([tabs.tabText(i) for i in range(tabs.count())],
                         ["General", "Abbreviations", "Window", "Look", "Keys", "Clipboard",
                      "KRunner"])
        # the keyword lives in the last tab
        self.assertIs(tabs.widget(6).isAncestorOf(dialog.prefix_edit), True)
        self.assertFalse(dialog.center_check.isChecked())
        self.assertEqual(dialog.paste_delay_spin.value(), 0.5)
        self.assertEqual(dialog.key_edits["key_paste"].keySequence().toString(), "Ctrl+Return")
        dialog.center_check.setChecked(True)
        dialog.paste_delay_spin.setValue(1.2)
        dialog.key_edits["key_paste"].setKeySequence(QKeySequence("Shift+Return"))
        dialog.key_edits["key_edit"].clear()  # empty: the usual one
        self.assertTrue(dialog.save())
        saved = tomllib.loads(support.CONFIG.read_text())["window"]
        self.assertEqual((saved["center"], saved["paste_delay"], saved["key_paste"],
                          saved["key_edit"]), (True, 1.2, "Shift+Return", "Alt+E"))
        # the same key for two actions: not saved, and said
        dialog.key_edits["key_template"].setKeySequence(QKeySequence("Shift+Return"))
        self.assertIn("the same key", dialog.key_problem())
        self.assertFalse(dialog.save())
        self.assertEqual(self.asked[-1][0], "Cannot save")
        dialog.close()

    def test_every_option_goes_round(self):
        """Each option, not at its default, is loaded into the dialog and saved back as
        it was (a field forgotten on either side would lose it)."""
        from py_abbr_ai import AI_DEFAULTS
        from py_abbr_config import CLIPBOARD_DEFAULTS, WINDOW_DEFAULTS
        from py_abbr_themes import THEMES

        family = settings.QFontComboBox().itemText(0)
        wanted = {
            "settings": {"prefix": "zz", "min_prefix_chars": 3, "cmd_timeout": 2.5,
                         "notify": False, "rank_by_use": False, "fuzzy": False,
                         "restore_clipboard": False, "erase_after_paste": True,
                         "quick_phrase": True, "language": "en",
                         "emoji_languages": ["es"], "disabled_groups": ["g1", "g2"]},
            "window": {"font": family, "font_size": 11.5,
                       "color_scheme": next(t for t in THEMES if t != "system"),
                       "width": 900, "rows": 12, "preview": False, "hide_on_blur": False,
                       "tray_icon": False, "center": True, "paste_delay": 1.5,
                       "key_copy": "Ctrl+J", "key_paste": "Ctrl+K", "key_plain": "Ctrl+L",
                       "key_template": "Alt+Y", "key_edit": "Alt+U", "key_settings": "Ctrl+;",
                       "key_keep": "Ctrl+B", "key_new": "Ctrl+M", "key_pin": "Ctrl+I",
                       "key_delete": "Ctrl+D", "recent": True, "recent_count": 7,
                       "density": "roomy", "numbers": False, "icons": False,
                       "alternate_rows": True, "group_headers": False, "key_hints": False,
                       "preview_lines": 9, "preview_font": "window", "opacity": 85,
                       "corners": "square", "border": False, "shadow": False,
                       "animate": False},
            "clipboard": {"history": "klipper", "max_items": 300, "max_size_mb": 2.5,
                          "images": False, "keep_contents": False, "primary": True,
                          "sync_selection": True, "exclude": ["keepassxc", "kate"],
                          "ignore": ["^secret", "x+"], "max_age_days": 30,
                          "max_images_mb": 250},
            "ai": {"backend": "api", "model": "m1", "timeout": 90.0,
                   "command": "/opt/claude", "effort": "high"},
        }
        # the test itself: every option of the program is in it, and none at its default
        self.assertEqual(set(wanted["window"]), set(WINDOW_DEFAULTS))
        self.assertEqual(set(wanted["clipboard"]), set(CLIPBOARD_DEFAULTS))
        self.assertEqual(set(wanted["ai"]), set(AI_DEFAULTS))
        self.assertEqual(set(settings.SETTING_DEFAULTS) - set(wanted["settings"]), set())
        for name, defaults in (("window", WINDOW_DEFAULTS), ("clipboard", CLIPBOARD_DEFAULTS),
                               ("ai", AI_DEFAULTS), ("settings", settings.SETTING_DEFAULTS)):
            for key, default in defaults.items():
                self.assertNotEqual(wanted[name][key], default, f"{name}.{key}")
        support.CONFIG.write_text(settings.dump_config(
            {**wanted["settings"], **{k: wanted[k] for k in ("window", "clipboard", "ai")}},
            settings.load_config(support.CONFIG)[1]))
        before = support.CONFIG.read_text()
        dialog = settings.SettingsDialog()
        dialog.set_dirty(True)
        self.assertTrue(dialog.save())
        dialog.close()
        after = tomllib.loads(support.CONFIG.read_text())
        for name, table in wanted.items():
            for key, value in table.items():
                self.assertEqual(after[name][key], value, f"{name}.{key}")
        self.assertEqual(support.CONFIG.read_text().split("[abbr]")[0].splitlines()[1:],
                         before.split("[abbr]")[0].splitlines()[1:])

    def test_sizes_follow_the_font(self):
        """A bigger font makes the dialogs bigger (on top of the scale of the screen,
        which Qt applies itself)."""
        from py_abbr_qt.QtWidgets import QWidget
        from py_abbr_widgets import by_font

        w = QWidget()
        small = by_font(w, 940, 600)
        font = w.font()
        font.setPointSizeF(font.pointSizeF() * 2)
        w.setFont(font)
        big = by_font(w, 940, 600)
        self.assertGreater(big[0], small[0] * 1.6)
        self.assertGreater(big[1], small[1] * 1.6)

    def test_every_option_marks_a_change(self):
        """Changing any option of BOUND marks the dialog as changed (Apply, the question
        when closing)."""
        from py_abbr_qt.QtWidgets import QCheckBox, QComboBox, QDoubleSpinBox, QSpinBox

        dialog = settings.SettingsDialog()
        for _, key, attr in settings.BOUND:
            dialog.set_dirty(False)
            w = getattr(dialog, attr)
            if isinstance(w, QCheckBox):
                w.setChecked(not w.isChecked())
            elif isinstance(w, (QSpinBox, QDoubleSpinBox)):
                w.setValue(w.minimum() if w.value() != w.minimum() else w.maximum())
            elif isinstance(w, QComboBox):
                w.setCurrentIndex((w.currentIndex() + 1) % w.count())
            self.assertTrue(dialog.dirty, key)
        dialog.close()

    def test_every_field_of_an_abbreviation_goes_round(self):
        """What is typed in each field reaches the abbreviation, and comes back when it is
        shown again."""
        dialog = settings.SettingsDialog()
        dialog.new_entry("zzfields", "x")
        fields = {"key": "zzfields2", "description": " a description ", "icon": "edit-copy",
                  "lazy": True, "fallback": True, "keywords": "k1, k2", "aliases": "zzf",
                  "group": "G", "when": "^http", "apps": "kate", "propagate_case": True,
                  "text": "  some {clipboard}\n", "ai": "Translate"}
        fields["action"] = dialog.action_combo.itemData(dialog.action_combo.count() - 1)
        fields["format"] = dialog.format_combo.itemData(dialog.format_combo.count() - 1)
        e = dialog.current()
        for key, attr in settings.ENTRY_FIELDS:
            settings.put_value(getattr(dialog, attr), fields[key])
            dialog._entry_changed()
        self.assertEqual({k: e[k] for k in fields}, fields)
        dialog.list.setCurrentRow(0)  # another one, then this one again
        dialog.select_key("zzfields2")
        self.assertEqual({k: settings.got_value(getattr(dialog, a), k not in settings.UNSTRIPPED)
                          for k, a in settings.ENTRY_FIELDS}, fields)
        dialog.close()

    def test_new_abbreviation_from_the_window(self):
        dialog = settings.SettingsDialog()
        count = len(dialog.entries)
        dialog.new_entry("zznew", "some text")
        self.assertEqual(len(dialog.entries), count + 1)
        self.assertEqual((dialog.current()["key"], dialog.current()["text"]),
                         ("zznew", "some text"))
        dialog.new_entry("SIG", "other")  # it exists: shown, not made again
        self.assertEqual(dialog.current()["key"], "sig")
        self.assertEqual(len(dialog.entries), count + 1)
        dialog.close()

    def test_global_shortcuts(self):
        import py_abbr_klipper as k
        from py_abbr_qt.QtGui import QKeySequence

        dialog = settings.SettingsDialog()  # without Plasma (the tests): fields off
        field = dialog.shortcut_fields[False]
        self.assertFalse(field.edit.isEnabled())
        self.assertFalse(field.note.isHidden())
        calls = []

        class Plasma:  # only what the dialog asks
            pass
        originals = (k.session_plasma, k.shortcut_of, k.set_shortcut)
        k.session_plasma = lambda: Plasma()
        k.shortcut_of = lambda plasma, clip: k.META_V if clip else 0
        k.set_shortcut = lambda plasma, clip, key: calls.append((clip, key)) or (
            ["org.kde.krunner.desktop/_launch"] if key == 0x04000000 | 0x20 else [])
        try:
            dialog = settings.SettingsDialog()
            edit, note = dialog.shortcut_fields[False].edit, dialog.shortcut_fields[False].note
            clip_edit = dialog.shortcut_fields[True].edit
            self.assertTrue(edit.isEnabled())
            self.assertTrue(note.isHidden())
            self.assertEqual(clip_edit.keySequence(), QKeySequence(k.META_V))
            self.assertFalse(dialog.dirty)
            edit.setKeySequence(QKeySequence("Meta+A"))
            self.assertTrue(dialog.dirty)
            self.assertTrue(dialog.save())
            self.assertEqual(calls, [(False, QKeySequence("Meta+A")[0].toCombined())])
            calls.clear()
            self.assertTrue(dialog.save())  # unchanged: nothing set again
            self.assertEqual(calls, [])
            edit.setKeySequence(QKeySequence("Ctrl+Space"))  # KRunner's: told, not set
            self.asked.clear()
            dialog.save()
            self.assertEqual(len(self.asked), 1)
            self.assertIn("krunner", self.asked[0][1])
        finally:
            k.session_plasma, k.shortcut_of, k.set_shortcut = originals

    def test_form(self):
        def fill():
            dialog = next(w for w in QApplication.topLevelWidgets()
                          if isinstance(w, QDialog) and w.isVisible())
            dialog.findChildren(QLineEdit)[0].setText("Ann")
            dialog.findChild(QCheckBox).setChecked(True)
            dialog.accept()

        QTimer.singleShot(50, fill)
        answers = run_form([["ask", "Name", ""], ["opt", "CV", "no"]], "Test")
        self.assertEqual(answers, ["Ann", "1"])

    def test_form_labels_are_plain_text(self):
        # the labels come from the abbreviation file (maybe an imported one): no HTML
        from py_abbr_qt.QtCore import Qt
        from py_abbr_qt.QtWidgets import QLabel

        seen = []

        def look():
            dialog = next(w for w in QApplication.topLevelWidgets()
                          if isinstance(w, QDialog) and w.isVisible())
            seen.extend((lb.text(), lb.textFormat()) for lb in dialog.findChildren(QLabel))
            dialog.reject()

        QTimer.singleShot(50, look)
        run_form([["ask", '<img src="file:///etc/x.png"><b>Name', ""]], "Test")
        self.assertIn(('<img src="file:///etc/x.png"><b>Name:', Qt.TextFormat.PlainText), seen)


if __name__ == "__main__":
    unittest.main()
