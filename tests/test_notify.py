"""Las notificaciones y el portapapeles: el texto se muestra y se copia como es, no como
marcado."""

import unittest

import support  # noqa: F401

import py_abbr_desktop as desktop


class Body(unittest.TestCase):
    def test_markup_is_escaped(self):
        # Plasma reads <b>, <a href> and <img> in a body; a body holds clipboard text,
        # answers and errors, so it goes escaped
        self.assertEqual(desktop.notify_body('<img src="x"> & <a href="y">'),
                         '&lt;img src="x"&gt; &amp; &lt;a href="y"&gt;')
        self.assertEqual(desktop.notify_body("plain"), "plain")


class PlainCopy(unittest.TestCase):
    def test_plain_text_is_copied_as_plain_text(self):
        # without --type, wl-copy guesses: a text that starts with <html> became HTML
        calls = []
        saved = desktop._write_with, desktop._dbus_klipper
        desktop._write_with = lambda text, *cmds: calls.append(cmds[0]) or True
        desktop._dbus_klipper = lambda: (_ for _ in ()).throw(RuntimeError("no Klipper"))
        try:
            desktop.set_clipboard("<html><img src=x></html>")
            desktop.set_primary("<b>x</b>")
        finally:
            desktop._write_with, desktop._dbus_klipper = saved
        self.assertEqual(calls, [["wl-copy", "--type", "text/plain"],
                                 ["wl-copy", "--primary", "--type", "text/plain"]])


if __name__ == "__main__":
    unittest.main()
