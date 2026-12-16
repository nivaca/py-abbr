# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Piezas de la interfaz que usan varias ventanas: la nota gris, el campo de un atajo
y el nombre de una tecla.

El diálogo de bienvenida y el de configuración piden la misma tecla global (la que
abre la ventana, y la del historial); antes cada uno tenía su propio campo.
"""

from py_abbr_qt.QtGui import QIcon, QKeySequence
from py_abbr_qt.QtWidgets import (
    QHBoxLayout,
    QKeySequenceEdit,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from py_abbr_i18n import language


def expanding(label: QLabel) -> QLabel:
    """Let a word-wrapped label take the whole width of a form row.

    Breeze's form layouts only widen fields that ask for it; a wrapped label left at its
    narrow size hint gets too little height, and its text runs into the next row.
    """
    policy = label.sizePolicy()  # keeps heightForWidth, which wrapping needs
    policy.setHorizontalPolicy(QSizePolicy.Policy.Expanding)
    label.setSizePolicy(policy)
    return label


def hint(html: str) -> QLabel:
    """A note in grey, under a field or above a group of them."""
    label = QLabel(html, wordWrap=True)
    label.setEnabled(False)  # renders in the theme's dimmed text colour
    return expanding(label)


BASE_LINE_PX = 18  # the line height of Plasma's usual font (Noto Sans 10), at 96 dpi


def by_font(widget: QWidget, *px: int) -> list[int]:
    """Sizes given for the usual font, grown or shrunk with widget's font. (Qt itself
    doubles them on a screen at scale 2: this is for a bigger or smaller font.)"""
    ratio = max(1, widget.fontMetrics().height()) / BASE_LINE_PX
    return [round(n * ratio) for n in px]


def one_key_edit() -> QKeySequenceEdit:
    """A field for one key combination (not a sequence of several)."""
    edit = QKeySequenceEdit()
    if hasattr(edit, "setMaximumSequenceLength"):  # Qt 6.5
        edit.setMaximumSequenceLength(1)
    return edit


def key_label(text: str) -> str:
    """How a key is written for people: Enter, not Return (Intro, in Spanish)."""
    # (PortableText: the native text is Qt's translation, "Retorno" in Spanish)
    label = QKeySequence(text).toString(QKeySequence.SequenceFormat.PortableText) \
        .replace("Return", "Enter")
    return label.replace("Enter", "Intro") if language() == "es" else label


def combined(sequence: QKeySequence) -> int:
    """The first combination of sequence as one int (Qt's keys and modifiers); 0 if none."""
    return sequence[0].toCombined() if sequence.count() else 0


class ShortcutField(QWidget):
    """A global key: the field, a Clear button, and a note for desktops without Plasma.

    tip, if given, is shown while the key can be set; note, while it can't.
    """

    def __init__(self, note: str, tip: str = "", parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        self.edit = one_key_edit()
        self.clear_button = QPushButton(QIcon.fromTheme("edit-clear"), "Clear")
        self.clear_button.clicked.connect(self.edit.clear)
        row.addWidget(self.edit, 1)
        row.addWidget(self.clear_button)
        layout.addLayout(row)
        self.note = hint(note)
        layout.addWidget(self.note)
        self.tip = hint(tip) if tip else None
        if self.tip is not None:
            layout.addWidget(self.tip)
        self.changed = self.edit.keySequenceChanged  # para conectar desde fuera

    def key(self) -> int:
        return combined(self.edit.keySequence())

    def set_key(self, key: int) -> None:
        self.edit.setKeySequence(QKeySequence(key) if key else QKeySequence())

    def text(self) -> str:
        """The key as the desktop writes it (Meta+Alt+Space)."""
        return self.edit.keySequence().toString(QKeySequence.SequenceFormat.NativeText)

    def set_available(self, on: bool) -> None:
        """On: the key can be set (Plasma). Off: the field is grey and the note says why."""
        for widget in (self.edit, self.clear_button):
            widget.setEnabled(on)
        self.note.setVisible(not on)
        if self.tip is not None:
            self.tip.setVisible(on)
