# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""El diálogo “Acerca de py-abbr”, que se abre desde el menú del icono de la bandeja.

Dice la versión, el autor, la licencia y dónde están el código, las versiones (con su
DOI de Zenodo) y la lista del software de otros que se usó. Abajo, en gris, las
versiones de Python y de Qt, que el botón Copiar lleva al portapapeles para un aviso
de error.
"""

import platform
import re
from html import escape
from pathlib import Path

from py_abbr_i18n import language, tr, translate_widgets
from py_abbr_icons import app_icon
from py_abbr_qt import BINDING
from py_abbr_qt.QtCore import Qt, qVersion
from py_abbr_qt.QtGui import QGuiApplication
from py_abbr_qt.QtWidgets import (QDialog, QDialogButtonBox, QHBoxLayout, QLabel,
                                  QPushButton, QVBoxLayout)
from py_abbr_widgets import by_font

HERE = Path(__file__).resolve().parent
NAME = "py-abbr"
AUTHOR = "Nicolas Vaughan"
EMAIL = "nicolasvaughan@proton.me"
REPOSITORY = "https://github.com/nivaca/py-abbr"
DOI = "10.5281/zenodo.24735541"  # the concept DOI: always the newest version
LICENSE_URL = "https://www.gnu.org/licenses/gpl-3.0.html"
ICON_PX = 64  # the icon at the top, for the usual font (by_font grows it)


def program_version() -> str:
    """__version__ of py_abbr.py, read without importing it (that would load the
    command line and everything it imports). "" if it isn't there."""
    try:
        text = (HERE / "py_abbr.py").read_text(encoding="utf-8")
    except OSError:
        return ""
    m = re.search(r'^__version__ = "([^"]+)"', text, re.M)
    return m[1] if m else ""


def binding_version() -> str:
    """The version of the Qt binding in use (PyQt6 or PySide6)."""
    if BINDING == "PyQt6":
        from PyQt6.QtCore import PYQT_VERSION_STR
        return PYQT_VERSION_STR
    import PySide6
    return PySide6.__version__


def versions_text() -> str:
    """One line for a bug report: py-abbr, Python, Qt and the binding."""
    return (f"{NAME} {program_version()} · Python {platform.python_version()} · "
            f"Qt {qVersion()} · {BINDING} {binding_version()}")


def credits_url() -> str:
    """The list of third-party software, in the language of the interface."""
    page = "TERCEROS_es.md" if language() == "es" else "THIRD-PARTY.md"
    return f"{REPOSITORY}/blob/main/docs/{page}"


def link(url: str, text: str) -> str:
    return f'<a href="{escape(url, quote=True)}">{escape(text)}</a>'


class AboutDialog(QDialog):
    """Who made py-abbr, under which licence, and where it lives."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("About py-abbr"))
        self.setWindowIcon(app_icon())
        layout = QVBoxLayout(self)

        # arriba: el icono, el nombre con la versión y qué es
        top = QHBoxLayout()
        icon = QLabel()
        side = by_font(self, ICON_PX)[0]
        icon.setPixmap(app_icon().pixmap(side, side))
        icon.setAlignment(Qt.AlignmentFlag.AlignTop)
        top.addWidget(icon)
        self.title = QLabel(
            f"<h2>{NAME} {escape(program_version())}</h2>"
            f"<p>{escape(tr('Abbreviations, filters and a clipboard history, in a window of its own and in KRunner.'))}</p>",
            wordWrap=True)
        top.addWidget(self.title, 1)
        layout.addLayout(top)

        # el autor, la licencia y los enlaces (se abren en el navegador)
        self.body = QLabel(wordWrap=True, openExternalLinks=True)
        self.body.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self.body.setText(
            f"<p>{escape(tr('Made by {}, Universidad de los Andes, Bogotá.').format(AUTHOR))}"
            f"<br>{link('mailto:' + EMAIL, EMAIL)}</p>"
            f"<p>{escape(tr('Free software, under the GNU General Public License, version 3 or later.'))}"
            f" {link(LICENSE_URL, 'GPL-3.0-or-later')}</p>"
            f"<p>{escape(tr('The code:'))} {link(REPOSITORY, REPOSITORY.removeprefix('https://'))}"
            f"<br>{escape(tr('Every version, with its DOI:'))} {link('https://doi.org/' + DOI, DOI)}"
            f"<br>{link(credits_url(), tr('Software of others that py-abbr uses or learnt from'))}</p>")
        layout.addWidget(self.body)

        # en gris: las versiones, para un aviso de error
        self.versions = QLabel(versions_text(), wordWrap=True)
        self.versions.setEnabled(False)
        self.versions.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.versions)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.copy_button = QPushButton("Copy Versions")
        self.copy_button.setToolTip("For a bug report: py-abbr, Python and Qt")
        buttons.addButton(self.copy_button, QDialogButtonBox.ButtonRole.ActionRole)
        self.copy_button.clicked.connect(self.copy_versions)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        translate_widgets(self)  # the button and its tooltip, in the language in use
        self.setMinimumWidth(by_font(self, 460)[0])  # con la letra: más ancho si ella lo es

    def copy_versions(self) -> None:
        QGuiApplication.clipboard().setText(versions_text())
        self.copy_button.setText(tr("Copied"))


def show_about(parent=None) -> None:
    """The dialog, modal, until it is closed."""
    AboutDialog(parent).exec()
