"""El diálogo “Acerca de py-abbr”: la versión, los enlaces, el español y el botón Copiar."""

import re
import unittest

import support

try:
    from py_abbr_qt.QtGui import QGuiApplication
    from py_abbr_qt.QtWidgets import QApplication

    import py_abbr_about as about
    import py_abbr_i18n as i18n

    APP = QApplication.instance() or QApplication([])
    QT = True
except ImportError:  # sin Qt: estas pruebas se saltan
    QT = False


@unittest.skipUnless(QT, "no Qt binding")
class About(unittest.TestCase):
    def setUp(self):
        support.desktop("")
        before = i18n.language()
        self.addCleanup(i18n.set_language, before)

    def test_version_is_the_programs(self):
        # the same number as py_abbr.__version__, read without importing it
        text = (about.HERE / "py_abbr.py").read_text()
        wanted = re.search(r'^__version__ = "(.+)"', text, re.M)[1]
        self.assertEqual(about.program_version(), wanted)
        dialog = about.AboutDialog()
        self.assertIn(f"py-abbr {wanted}", dialog.title.text())

    def test_links_and_licence(self):
        i18n.set_language("en")
        dialog = about.AboutDialog()  # kept: its labels go with it
        body = dialog.body.text()
        for wanted in ("mailto:nicolasvaughan@proton.me", "https://github.com/nivaca/py-abbr",
                       "https://doi.org/10.5281/zenodo.24735541", "GPL-3.0-or-later",
                       "docs/THIRD-PARTY.md"):
            self.assertIn(wanted, body)
        # el correo del autor es siempre este, nunca otro
        self.assertEqual(re.findall(r"[\w.]+@[\w.]+", body), ["nicolasvaughan@proton.me"] * 2)

    def test_spanish(self):
        # todo en español, y la lista de terceros en su versión española
        i18n.set_language("es")
        dialog = about.AboutDialog()
        self.assertEqual(dialog.windowTitle(), "Acerca de py-abbr")
        self.assertIn("Hecho por Nicolas Vaughan", dialog.body.text())
        self.assertIn("docs/TERCEROS_es.md", dialog.body.text())
        self.assertEqual(dialog.copy_button.text(), "Copiar las versiones")

    def test_copy_versions(self):
        i18n.set_language("en")
        dialog = about.AboutDialog()
        dialog.copy_button.click()
        copied = QGuiApplication.clipboard().text()
        self.assertTrue(copied.startswith(f"py-abbr {about.program_version()} · Python 3."))
        self.assertIn(f"{about.BINDING} ", copied)
        self.assertEqual(dialog.copy_button.text(), "Copied")

    def test_width_follows_the_font(self):
        # with a font twice as big, the dialog is wider (HiDPI: the scale on top of it)
        small = about.AboutDialog()
        big = about.AboutDialog()
        font = big.font()
        font.setPointSizeF(font.pointSizeF() * 2)
        big.setFont(font)
        big.setMinimumWidth(about.by_font(big, 460)[0])
        self.assertGreater(big.minimumWidth(), small.minimumWidth() * 1.6)


if __name__ == "__main__":
    unittest.main()
