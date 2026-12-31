"""Las notificaciones: el texto de dentro se muestra como es, no como marcado."""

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


if __name__ == "__main__":
    unittest.main()
