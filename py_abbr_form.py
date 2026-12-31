#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Nicolas Vaughan
"""Un solo diálogo para todas las preguntas de una abreviatura: {ask}, {asktext},
{choose}, {opt} y {askdate}.

El motor lo arranca con el título de la ventana como argumento y las preguntas por la
entrada estándar, como una lista JSON de [nombre, etiqueta, valor por omisión].
Escribe las respuestas como una lista JSON en el mismo orden y sale con 0; con 1 si se
canceló, y con 2 si no puede correr (entonces se usa un kdialog por pregunta). El
diálogo de configuración llama a run_form directamente.
"""

import json
import sys

from py_abbr_template import YES, choices


def run_form(prompts: list, title: str = "py-abbr", parent=None) -> list[str] | None:
    """Show the form; the answers in prompt order, or None if cancelled."""
    from py_abbr_qt.QtCore import QDate, Qt
    from py_abbr_qt.QtWidgets import (
        QCheckBox, QComboBox, QDateEdit, QDialog, QDialogButtonBox, QFormLayout, QLabel,
        QLineEdit, QPlainTextEdit,
    )

    from py_abbr_widgets import by_font  # (Qt también: solo aquí)

    dlg = QDialog(parent)
    dlg.setWindowTitle(title)
    dlg.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
    dlg.setMinimumWidth(*by_font(dlg, 420))  # (en proporción a la letra)
    form = QFormLayout(dlg)
    getters = []
    for name, label, default in prompts:
        if name == "opt":
            w = QCheckBox(label, checked=default.strip().lower() in YES)
            form.addRow("", w)
            getters.append(lambda w=w: "1" if w.isChecked() else "")
            continue
        if name == "askdate":
            start = QDate.fromString(default.strip(), "yyyy-MM-dd")
            w = QDateEdit(start if start.isValid() else QDate.currentDate(), calendarPopup=True)
            w.setDisplayFormat("yyyy-MM-dd")
            getters.append(lambda w=w: w.date().toString("yyyy-MM-dd"))
        elif name == "choose":
            w = QComboBox()
            w.addItems(choices(default))
            getters.append(w.currentText)
        elif name == "asktext":
            w = QPlainTextEdit(default)
            w.setTabChangesFocus(True)
            getters.append(w.toPlainText)
        else:
            w = QLineEdit(default)
            getters.append(w.text)
        # the label comes from the abbreviation file: plain text, never HTML
        form.addRow(QLabel(f"{label}:", textFormat=Qt.TextFormat.PlainText), w)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    buttons.accepted.connect(dlg.accept)
    buttons.rejected.connect(dlg.reject)
    form.addRow(buttons)
    dlg.activateWindow()
    if dlg.exec() != QDialog.DialogCode.Accepted:
        return None
    return [get() for get in getters]


def apply_config_look(app) -> None:
    """The color theme and the language of the configuration, for this application."""
    import tomllib

    from py_abbr_config import CONFIG_FILE, window_settings
    from py_abbr_i18n import install_qt_translations, set_language
    from py_abbr_themes import apply_theme

    try:
        data = tomllib.loads(CONFIG_FILE.read_text())
    except (OSError, tomllib.TOMLDecodeError):
        data = {}
    window = window_settings(data.get("window", {}), data.get("settings", {}))
    apply_theme(app, window["color_scheme"])
    set_language(str(data.get("settings", {}).get("language", "auto")))
    install_qt_translations(app)  # OK, Cancel… in the language in use


def main() -> None:
    try:
        from py_abbr_qt.QtWidgets import QApplication
    except ImportError as e:  # ni PyQt6 ni PySide6: el runner pregunta con kdialog
        print(e, file=sys.stderr)
        sys.exit(2)
    try:
        prompts = json.load(sys.stdin)
        app = QApplication(sys.argv[:1])
        app.setApplicationName("py-abbr-form")
        app.setDesktopFileName("py-abbr-form")
        apply_config_look(app)  # los colores y el idioma de la ventana, también aquí
        answers = run_form(prompts, sys.argv[1] if len(sys.argv) > 1 else "py-abbr")
    except Exception as e:  # exit 1 would read as "cancelled"
        print(e, file=sys.stderr)
        sys.exit(2)
    if answers is None:
        sys.exit(1)
    print(json.dumps(answers))


if __name__ == "__main__":
    main()
